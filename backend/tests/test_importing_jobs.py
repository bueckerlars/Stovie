import time
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy.orm import sessionmaker

from importing_fakes import FakeImportingUow, FakeJobRepo
from recipes_fakes import FakeBlobs, World
from stovie.modules.identity.api import Actor, Role
from stovie.modules.importing.adapters.outbound.extractor import SchemaOrgExtractor
from stovie.modules.importing.adapters.outbound.pdf import PdfiumReader
from stovie.modules.importing.adapters.outbound.persistence import SqlImportingUow
from stovie.modules.importing.application.jobs import AI_JOBS_PER_HOUR, ImportJobs, Source
from stovie.modules.importing.application.limits import DEFAULT, AiLimits
from stovie.modules.importing.application.ports import (
    ExtractionFailed,
    FetchedPage,
    GenerateRequest,
    NoRecipeFound,
    NoVisionModel,
)
from stovie.modules.importing.application.use_cases import ImportService
from stovie.modules.importing.domain.job import (
    AssetKind,
    ImportJob,
    JobError,
    JobStatus,
    SourceAsset,
    SourceType,
)
from stovie.modules.recipes import api as recipes_api
from stovie.modules.recipes.api import IngredientInput, RecipeDraft, StepIngredients
from stovie.platform.kernel.errors import ConflictError, NotFoundError, RateLimitedError, ValidationFailed
from stovie.platform.kernel.events import EventBus
from stovie.platform.kernel.ids import Uuid7Generator, uuid7
from stovie.platform.persistence import create_sqlite_engine
from stovie.platform.persistence.alembic_setup import upgrade_to_head
from test_importing_extractor import FIX

T0 = datetime(2026, 1, 1, tzinfo=UTC)


def job(**kw):
    defaults = {"source_type": SourceType.TEXT, "status": JobStatus.QUEUED, "created_by": uuid4()}
    return ImportJob(**({"id": uuid7(), "created_at": T0, "updated_at": T0} | defaults | kw))


# Domain: the status machine


def test_happy_path_and_retry():
    j = job()
    j.start(T0)
    assert (j.status, j.attempts) == (JobStatus.EXTRACTING, 1)
    j.fail(JobError("x", "kaputt"), T0)
    j.requeue(T0)
    assert j.error is None and j.status is JobStatus.QUEUED
    j.start(T0)
    j.to_review({"draft": {}}, True, T0)
    j.done(uuid4(), T0)
    assert j.status is JobStatus.DONE and j.used_ai and not j.discardable


@pytest.mark.parametrize(
    ("status", "move"),
    [
        (JobStatus.QUEUED, "to_review"),
        (JobStatus.REVIEW, "start"),
        (JobStatus.DONE, "requeue"),
        (JobStatus.REVIEW, "requeue"),
        (JobStatus.QUEUED, "done"),
    ],
)
def test_illegal_moves(status, move):
    j = job(status=status)
    args = {"to_review": ({}, False, T0), "start": (T0,), "requeue": (T0,), "done": (uuid4(), T0)}[move]
    with pytest.raises(ConflictError):
        getattr(j, move)(*args)


def test_discardable_only_when_not_running_and_not_saved():
    assert [s for s in JobStatus if job(status=s).discardable] == [
        JobStatus.QUEUED,
        JobStatus.REVIEW,
        JobStatus.FAILED,
    ]


# Repository contract: the fake and SQLAlchemy behave the same.


@pytest.fixture(params=["fake", "sql"])
def uow(request, tmp_path):
    if request.param == "fake":
        repo = FakeJobRepo()
        return lambda: FakeImportingUow(repo)
    engine = create_sqlite_engine(tmp_path / "t.db")
    upgrade_to_head(engine)
    sessions = sessionmaker(engine, expire_on_commit=False)
    return lambda: SqlImportingUow(sessions, EventBus())


def save(uow, *jobs, assets=()):
    with uow() as u:
        for j in jobs:
            u.jobs.add(j)
        for a in assets:
            u.jobs.add_asset(a)
        u.commit()


def test_contract_round_trip_and_update(uow):
    j = job(draft_json={"draft": {"title": "x"}}, error=JobError("c", "d"), used_ai=True)
    save(uow, j)
    with uow() as u:
        assert u.jobs.get(j.id) == j
        j.status, j.error = JobStatus.EXTRACTING, None
        u.jobs.update(j)
        u.commit()
    with uow() as u:
        assert u.jobs.get(j.id) == j
        assert u.jobs.get(uuid4()) is None


def test_contract_claims_the_oldest_queued_job_once(uow):
    old, new, busy = job(), job(created_at=T0 + timedelta(1)), job(status=JobStatus.REVIEW)
    save(uow, new, old, busy)
    claimed = []
    for _ in range(3):
        with uow() as u:
            claimed.append(u.jobs.claim_next(T0 + timedelta(2)))
            u.commit()
    assert [c and c.id for c in claimed] == [old.id, new.id, None]
    assert claimed[0].status is JobStatus.EXTRACTING and claimed[0].attempts == 1
    with uow() as u:
        assert u.jobs.get(old.id).status is JobStatus.EXTRACTING


def test_contract_open_jobs_and_ai_count(uow):
    me = uuid4()
    a = job(created_by=me, used_ai=True)
    b = job(created_by=me, created_at=T0 + timedelta(1), status=JobStatus.FAILED)
    done = job(created_by=me, status=JobStatus.DONE, used_ai=True, created_at=T0 + timedelta(2))
    save(uow, a, b, done, job(used_ai=True))
    with uow() as u:
        assert [j.id for j in u.jobs.open_jobs(me)] == [b.id, a.id]
        for user, hours in ((me, 0), (uuid4(), 0), (me, 2)):
            u.jobs.record_ai_use(user, T0 + timedelta(hours=hours))
        u.jobs.delete(a.id)
        u.commit()
    with uow() as u:  # whatever happens to the jobs
        assert u.jobs.count_ai_since(me, T0 - timedelta(seconds=1)) == 2
        assert u.jobs.count_ai_since(me, T0) == 1
        u.jobs.forget_ai_uses(T0 + timedelta(hours=2))
        u.jobs.record_ai_use(me, T0 + timedelta(hours=3))
        assert u.jobs.count_ai_since(me, T0 - timedelta(seconds=1)) == 2  # the oldest is forgotten
        assert u.jobs.ai_uses_since(T0 + timedelta(hours=2))[me] == 2  # from then on, inclusive
        u.jobs.set_ai_limit(me, 5)
        u.jobs.set_ai_limit(me, None)
        assert u.jobs.ai_limits() == {me: None}
        u.jobs.delete_ai_limit(me)
        assert u.jobs.ai_limits() == {}


@pytest.mark.skipif(not hasattr(time, "tzset"), reason="needs tzset")
@pytest.mark.parametrize("zone", ["America/New_York", "Europe/Berlin"])
def test_times_do_not_depend_on_the_servers_time_zone(uow, monkeypatch, zone):
    monkeypatch.setenv("TZ", zone)
    time.tzset()
    try:
        j = job()
        save(uow, j)
        with uow() as u:
            u.jobs.record_ai_use(j.created_by, T0)
            assert u.jobs.count_ai_since(j.created_by, T0 - timedelta(minutes=1)) == 1
            assert u.jobs.count_ai_since(j.created_by, T0 + timedelta(minutes=1)) == 0
            assert u.jobs.claim_next(T0).updated_at == T0
            u.jobs.move(j.id, JobStatus.EXTRACTING, JobStatus.QUEUED, T0 + timedelta(1))
            u.commit()
        with uow() as u:
            assert u.jobs.get(j.id).updated_at == T0 + timedelta(1)
    finally:
        monkeypatch.undo()
        time.tzset()


def test_contract_assets_link_and_cascade(uow):
    j, recipe = job(), uuid4()
    p2 = SourceAsset(uuid7(), j.id, AssetKind.IMAGE, "image/webp", blob_path="ab/" + "c" * 32, page_no=2)
    p1 = SourceAsset(uuid7(), j.id, AssetKind.IMAGE, "image/webp", blob_path="ab/" + "d" * 32, page_no=1)
    save(uow, j, assets=[p2, p1])
    with uow() as u:
        assert u.jobs.assets(j.id) == [p1, p2]
        assert u.jobs.get_asset(p1.id) == p1
        u.jobs.link_assets(j.id, recipe)
        u.commit()
    with uow() as u:
        assert [a.id for a in u.jobs.recipe_assets(recipe)] == [p1.id, p2.id]
        u.jobs.delete(j.id)
        u.commit()
    with uow() as u:
        assert u.jobs.get(j.id) is None and u.jobs.get_asset(p1.id) is None


# Use cases against fakes


class Fetcher:
    def fetch_html(self, url):
        page = "https://koch.example/r/1"
        return FetchedPage(
            url, (FIX / "chefkoch_jsonld.html").read_text() if url.split("?")[0] == page else "<p>x</p>"
        )

    def fetch_image(self, url, max_bytes):
        raise AssertionError("no image in these tests")


class Model:
    def __init__(self):
        self.fail: Exception | None = None
        self.vision = True
        self.images: list[bytes] = []
        self.texts: list[str] = []
        self.requests: list[GenerateRequest] = []

    def extract(self, text, user_id, known_tags):
        self.texts.append(text)
        if self.fail:
            raise self.fail
        return RecipeDraft(title="Suppe", ingredients=[IngredientInput(raw_text="1 l Wasser")])

    def generate(self, request, user_id, known_tags):
        self.requests.append(request)
        return self.extract("", user_id, known_tags)

    def extract_images(self, images, user_id, known_tags):
        if not self.vision:
            raise NoVisionModel
        self.images = images
        return self.extract("", user_id, known_tags)


class Clock:
    t = T0

    def now(self):
        return self.t


@pytest.fixture
def world(monkeypatch):
    w = World()
    monkeypatch.setattr(recipes_api, "_service", w.service)
    repo, blobs, model, clock = FakeJobRepo(), FakeBlobs(), Model(), Clock()
    imports = ImportService(Fetcher(), SchemaOrgExtractor())
    imports.model_extractor = model
    jobs = ImportJobs(lambda: FakeImportingUow(repo), blobs, imports, PdfiumReader(), clock, Uuid7Generator())
    return jobs, repo, blobs, model, clock, Actor(uuid4(), Role.MEMBER)


def test_text_job_runs_to_review_and_is_confirmed(world):
    jobs, repo, blobs, _, _, me = world
    j = jobs.submit(Source(text="  Suppe: 1 l Wasser "), me)
    assert j.status is JobStatus.QUEUED and j.used_ai
    (asset,) = repo.assets(j.id)
    assert asset.kind is AssetKind.TEXT and blobs.get(asset.blob_path) == b"Suppe: 1 l Wasser"
    assert jobs.run_next() and not jobs.run_next()
    view = jobs.get(j.id, me)
    assert view.job.status is JobStatus.REVIEW and view.preview.draft.title == "Suppe"
    assert view.preview.draft.ingredients[0].quantity == 1
    result = jobs.confirm(j.id, view.preview.draft, me)
    assert jobs.get(j.id, me).job.recipe_id == result.id
    assert repo.recipe_assets(result.id) == [replace(asset, recipe_id=result.id)]
    assert w_origin(result.id, me) == "import_text"
    assert jobs.list_open(me) == []
    with pytest.raises(ConflictError):
        jobs.confirm(j.id, view.preview.draft, me)


def w_origin(recipe_id, actor):
    return recipes_api._service.get(recipe_id, actor).recipe.origin


def test_url_job_keeps_the_link_and_needs_no_model(world):
    jobs, repo, *_, me = world
    jobs._imports.model_extractor = None
    j = jobs.submit(Source(url="https://koch.example/r/1?utm_source=x"), me)
    assert not j.used_ai and repo.assets(j.id)[0].url == "https://koch.example/r/1?utm_source=x"
    jobs.run_next()
    view = jobs.get(j.id, me)
    assert view.preview.draft.title == "Spaghetti Bolognese" and not view.job.used_ai
    with pytest.raises(NotFoundError):
        jobs.submit(Source(text="x"), me)


def test_image_job_keeps_processed_pages(world):
    jobs, repo, blobs, model, _, me = world
    j = jobs.submit(Source(files=[b"p1", b"p2"]), me)
    assert [(a.page_no, blobs.get(a.blob_path)) for a in repo.assets(j.id)] == [(1, b"p1"), (2, b"p2")]
    jobs.run_next()
    assert model.images == [b"p1", b"p2"]
    with pytest.raises(ValidationFailed):
        jobs.submit(Source(files=[b"x"] * 11), me)
    with pytest.raises(ValidationFailed):
        jobs.submit(Source(files=[b"bad"]), me)
    with pytest.raises(ValidationFailed):
        jobs.submit(Source(text=" "), me)


def test_failures_keep_the_source_and_store_only_code_and_detail(world):
    jobs, repo, blobs, model, _, me = world
    model.fail = NoRecipeFound("In diesem Text wurde kein Rezept erkannt.")
    j = jobs.submit(Source(text="Hallo"), me)
    jobs.run_next()
    failed = jobs.get(j.id, me).job
    assert failed.status is JobStatus.FAILED
    assert failed.error == JobError("no_recipe_found", "In diesem Text wurde kein Rezept erkannt.")
    model.fail = RuntimeError("secret model answer")
    jobs.retry(j.id, me)
    jobs.run_next()
    assert "secret" not in jobs.get(j.id, me).job.error.detail
    model.fail = ExtractionFailed()
    jobs.retry(j.id, me)
    jobs.run_next()
    assert jobs.get(j.id, me).job.error.code == "extraction_failed"
    assert repo.assets(j.id) and blobs.data
    model.fail = None
    jobs.retry(j.id, me)
    jobs.run_next()
    assert jobs.get(j.id, me).job.status is JobStatus.REVIEW
    with pytest.raises(ConflictError):
        jobs.retry(j.id, me)


def test_only_the_owner_sees_and_discards(world):
    jobs, repo, blobs, _, _, me = world
    j = jobs.submit(Source(text="Suppe"), me)
    other = Actor(uuid4(), Role.ADMIN)
    for call in (jobs.get, jobs.retry, jobs.discard):
        with pytest.raises(NotFoundError):
            call(j.id, other)
    assert jobs.list_open(other) == []
    assert [x.id for x in jobs.list_open(me)] == [j.id]
    jobs.discard(j.id, me)
    assert repo.get(j.id) is None and repo.assets(j.id) == [] and not blobs.data


def test_a_running_job_cannot_be_discarded(world):
    jobs, repo, _, _, clock, me = world
    j = jobs.submit(Source(text="Suppe"), me)
    repo.claim_next(clock.now())
    with pytest.raises(ConflictError):
        jobs.discard(j.id, me)


def test_rate_limit_counts_ai_jobs_per_user_and_hour(world):
    jobs, _, blobs, _, clock, me = world
    for _ in range(AI_JOBS_PER_HOUR):
        jobs.submit(Source(text="Suppe"), me)
    stored = len(blobs.data)
    with pytest.raises(RateLimitedError):
        jobs.submit(Source(text="Suppe"), me)
    assert len(blobs.data) == stored  # the refused source is not kept
    jobs.submit(Source(text="Suppe"), Actor(uuid4(), Role.MEMBER))
    clock.t += timedelta(hours=1)
    jobs.submit(Source(text="Suppe"), me)


def test_monthly_limit_own_value_beats_the_default(world):
    jobs, repo, blobs, _, clock, me = world
    limits = AiLimits(lambda: FakeImportingUow(repo), clock)
    admin, other = Actor(uuid4(), Role.ADMIN), Actor(uuid4(), Role.MEMBER)
    clock.t = datetime(2026, 12, 31, 12, tzinfo=UTC)
    limits.set(admin, DEFAULT, 1)
    limits.set(admin, me.id, 2)
    jobs.submit(Source(text="Suppe"), me)
    clock.t += timedelta(hours=2)  # past the hourly window: the month still counts it
    jobs.submit(Source(text="Suppe"), me)
    stored = len(blobs.data)
    with pytest.raises(RateLimitedError) as e:
        jobs.submit(Source(text="Suppe"), me)
    assert e.value.code == "ai_limit_reached" and "Ab 1. Januar" in e.value.detail
    assert len(blobs.data) == stored
    jobs.submit(Source(text="Suppe"), other)
    with pytest.raises(RateLimitedError):
        jobs.submit(Source(text="Suppe"), other)
    usage, resets_at = limits.mine(me)
    assert (usage.used, usage.limit, resets_at) == (2, 2, datetime(2027, 1, 1, tzinfo=UTC))

    limits.set(admin, me.id, None)  # unlimited although the default is 1
    jobs.submit(Source(text="Suppe"), me)
    limits.set(admin, me.id, 0)
    with pytest.raises(RateLimitedError) as e:
        jobs.submit(Source(text="Suppe"), me)
    assert e.value.code == "ai_disabled"
    limits.unset(admin, me.id)
    assert limits.mine(me)[0].limit == 1
    assert {u.user_id: u.used for u in limits.overview(admin).users} == {me.id: 3, other.id: 1}

    clock.t = datetime(2027, 1, 1, tzinfo=UTC)
    jobs.submit(Source(text="Suppe"), me)


def test_only_admins_see_and_change_limits(world):
    _, repo, _, _, clock, me = world
    limits = AiLimits(lambda: FakeImportingUow(repo), clock)
    for call in (
        lambda: limits.overview(me),
        lambda: limits.set(me, me.id, None),
        lambda: limits.unset(me, me.id),
    ):
        with pytest.raises(NotFoundError):
            call()
    assert repo.ai_limits() == {}


def test_a_restarted_link_job_is_not_counted_twice_but_a_retry_is(world):
    jobs, repo, _, _, _, me = world
    j = jobs.submit(Source(url="https://koch.example/blog"), me)  # no structured data: the model reads it
    jobs.run_next()
    assert len(repo.ai_uses) == 1
    repo.jobs[j.id].status = JobStatus.EXTRACTING  # as if the worker had died after counting
    jobs.recover()
    jobs.run_next()
    assert len(repo.ai_uses) == 1
    repo.jobs[j.id].status = JobStatus.FAILED
    jobs.retry(j.id, me)
    jobs.run_next()
    assert len(repo.ai_uses) == 2


def test_text_pdf_goes_to_the_text_model_and_keeps_its_pages(world):
    jobs, repo, blobs, model, _, me = world
    data = (FIX / "text.pdf").read_bytes()
    j = jobs.submit(Source(files=[data]), me)
    assert j.source_type is SourceType.PDF and blobs.get(repo.assets(j.id)[0].blob_path) == data
    jobs.run_next()
    view = jobs.get(j.id, me)
    assert view.preview.draft.origin == "import_pdf" and model.images == []
    assert model.texts[0].startswith("Linsensuppe\nZutaten:") and "30 Minuten" in model.texts[0]
    assert [(a.kind, a.mime, a.page_no) for a in view.assets] == [
        (AssetKind.PDF, "application/pdf", None),
        (AssetKind.PAGE, "image/webp", 1),
    ]
    page = blobs.get(view.assets[1].blob_path)  # the fake processor keeps the rendered JPEG
    assert page[:3] == b"\xff\xd8\xff"
    result = jobs.confirm(j.id, view.preview.draft, me)
    assert w_origin(result.id, me) == "import_pdf"


def test_scanned_pdf_goes_to_the_vision_model_or_fails_without_one(world):
    jobs, _, _, model, _, me = world
    model.vision = False
    j = jobs.submit(Source(files=[(FIX / "scanned.pdf").read_bytes()]), me)
    jobs.run_next()
    failed = jobs.get(j.id, me).job
    assert failed.error == JobError("no_vision_model", "Für gescannte PDFs ist ein Bildmodell nötig.")
    model.vision = True
    jobs.retry(j.id, me)
    jobs.run_next()
    view = jobs.get(j.id, me)
    assert view.job.status is JobStatus.REVIEW and len(model.images) == 1
    assert [a.kind for a in view.assets].count(AssetKind.PAGE) == 1  # the retry rendered no second copy


def test_pdf_upload_rules(world):
    jobs, *_, me = world
    pdf = (FIX / "text.pdf").read_bytes()
    with pytest.raises(ValidationFailed):
        jobs.submit(Source(files=[pdf, pdf]), me)
    with pytest.raises(ValidationFailed, match="15 MB"):
        jobs.submit(Source(files=[pdf + b" " * 15 * 1024 * 1024]), me)
    j = jobs.submit(Source(files=[b"%PDF-1.4 kaputt"]), me)
    jobs.run_next()
    assert jobs.get(j.id, me).job.error.code == "pdf_invalid"


def test_contract_move_only_from_the_expected_status(uow):
    j = job(status=JobStatus.REVIEW)
    save(uow, j)
    with uow() as u:
        assert u.jobs.move(j.id, JobStatus.REVIEW, JobStatus.DONE, T0)
        assert not u.jobs.move(j.id, JobStatus.REVIEW, JobStatus.DONE, T0)
        u.commit()
    with uow() as u:
        assert u.jobs.get(j.id).status is JobStatus.DONE


def test_a_job_is_confirmed_once(world, monkeypatch):
    jobs, repo, _, _, _, me = world
    j = jobs.submit(Source(text="Suppe"), me)
    jobs.run_next()
    draft = jobs.get(j.id, me).preview.draft

    def broken(*_):
        raise RuntimeError("database locked")

    real = jobs._imports.save
    monkeypatch.setattr(jobs._imports, "save", broken)
    with pytest.raises(RuntimeError):
        jobs.confirm(j.id, draft, me)
    assert repo.get(j.id).status is JobStatus.REVIEW  # nothing saved: confirmable again

    saved = []

    def save_while_another_confirms(*args):
        with pytest.raises(ConflictError):  # e.g. a double click: the second call loses
            jobs.confirm(j.id, draft, me)
        saved.append(real(*args))
        return saved[-1]

    monkeypatch.setattr(jobs._imports, "save", save_while_another_confirms)
    result = jobs.confirm(j.id, draft, me)
    assert len(saved) == 1 and repo.get(j.id).recipe_id == result.id
    with pytest.raises(ConflictError):
        jobs.confirm(j.id, draft, me)


# Generated recipes (ADR-0027)

REQUEST = GenerateRequest(["Möhren", "Reis"], cuisine="indisch", max_minutes=30, extra_items=2)


def test_generated_recipe_from_request_to_saved(world):
    jobs, repo, _, model, _, me = world
    j = jobs.submit(Source(request=REQUEST), me)
    assert j.source_type is SourceType.GENERATE and j.used_ai
    assert jobs.run_next() and model.requests == [REQUEST]
    view = jobs.get(j.id, me)
    assert view.request == REQUEST and view.assets == [] and view.preview.draft.origin == "ai_generated"
    result = jobs.confirm(j.id, view.preview.draft, me)
    assert w_origin(result.id, me) == "ai_generated"
    # The request is no original: it never shows up with the recipe.
    (asset,) = repo.recipe_assets(result.id)
    assert jobs.recipe_sources(result.id, me) == []
    with pytest.raises(NotFoundError):
        jobs.source(asset.id, me)


def test_refine_takes_the_place_of_the_draft_and_survives_a_failure(world):
    jobs, repo, blobs, model, _, me = world
    old = jobs.submit(Source(request=REQUEST), me)
    refined = RecipeDraft(
        title="Curry",
        ingredients=[IngredientInput("1,5 kg Möhren", Decimal("1.5"), None, "kg", "Möhren")],
        steps=["Kochen."],
        tags=["Reis"],
        step_ingredients=[StepIngredients((0,), ()), None],
    )

    def change(r):
        return replace(r, refine=refined, wish="schärfer")

    with pytest.raises(ConflictError):  # not ready yet
        jobs.replace(old.id, change, me)
    jobs.run_next()
    with pytest.raises(NotFoundError):
        jobs.replace(old.id, change, Actor(uuid4(), Role.ADMIN))
    model.fail = ExtractionFailed()
    new = jobs.replace(old.id, change, me)
    assert jobs.run_next() and jobs.get(new.id, me).job.status is JobStatus.FAILED
    assert jobs.get(old.id, me).preview  # the draft is still there
    model.fail = None
    jobs.retry(new.id, me)
    jobs.run_next()
    assert jobs.get(old.id, me).preview  # may be open in a form
    assert [j.id for j in jobs.list_open(me)] == [new.id]
    last = jobs.replace(new.id, change, me)
    assert {j.id for j in jobs.list_open(me)} == {last.id, new.id}
    jobs.run_next()
    jobs.confirm(last.id, jobs.get(last.id, me).preview.draft, me)
    assert list(repo.jobs) == [last.id] and len(repo.assets_) == len(blobs.data) == 1
    assert model.requests[-1] == replace(REQUEST, refine=refined, wish="schärfer")


def test_only_generated_drafts_can_be_replaced(world):
    jobs, _, _, _, _, me = world
    j = jobs.submit(Source(text="Suppe"), me)
    jobs.run_next()
    with pytest.raises(NotFoundError):
        jobs.replace(j.id, lambda r: r, me)


def test_generations_share_the_limit_with_imports(world):
    jobs, _, blobs, _, _, me = world
    for _ in range(AI_JOBS_PER_HOUR - 1):
        jobs.submit(Source(text="Suppe"), me)
    jobs.submit(Source(request=REQUEST), me)
    kept = len(blobs.data)
    with pytest.raises(RateLimitedError):
        jobs.submit(Source(request=REQUEST), me)
    assert len(blobs.data) == kept


def test_generation_limits(world):
    jobs, _, _, _, _, me = world
    long = RecipeDraft(title="x", steps=["x" * 5000] * 20)
    with pytest.raises(ValidationFailed):
        jobs.submit(Source(request=replace(REQUEST, refine=long)), me)
    jobs._imports.model_extractor = None
    with pytest.raises(NotFoundError):
        jobs.submit(Source(request=REQUEST), me)


def test_refine_keeps_what_the_user_wrote(world):
    jobs, _, _, _, _, me = world
    old = jobs.submit(Source(request=REQUEST), me)
    jobs.run_next()
    mine = RecipeDraft(
        title="Curry", note="ohne Knoblauch", source_text="Oma", source_url="https://o.example"
    )
    new = jobs.replace(old.id, lambda r: replace(r, refine=mine, wish="schärfer"), me)
    jobs.run_next()
    draft = jobs.get(new.id, me).preview.draft
    assert (draft.note, draft.source_text, draft.source_url) == ("ohne Knoblauch", "Oma", "https://o.example")


def test_the_limit_holds_when_jobs_are_replaced_discarded_or_retried(world):
    jobs, _, _, model, _, me = world
    j = jobs.submit(Source(request=REQUEST), me)
    jobs.run_next()
    j = jobs.replace(j.id, lambda r: r, me)
    jobs.run_next()
    jobs.discard(j.id, me)
    model.fail = ExtractionFailed()
    j = jobs.submit(Source(text="Suppe"), me)
    for _ in range(AI_JOBS_PER_HOUR - 3):
        jobs.run_next()
        jobs.retry(j.id, me)
    jobs.run_next()
    with pytest.raises(RateLimitedError):
        jobs.retry(j.id, me)
    with pytest.raises(RateLimitedError):
        jobs.submit(Source(request=REQUEST), me)


def test_a_link_counts_only_if_it_needs_the_model(world):
    jobs, _, _, model, _, me = world
    for _ in range(AI_JOBS_PER_HOUR):
        jobs.submit(Source(text="Suppe"), me)
    while jobs.run_next():
        pass
    model.texts.clear()
    plain = jobs.submit(Source(url="https://koch.example/r/1"), me)
    other = jobs.submit(Source(url="https://koch.example/blog"), me)
    while jobs.run_next():
        pass
    assert jobs.get(plain.id, me).preview
    assert jobs.get(other.id, me).job.error.detail.startswith("Zu viele KI-Anfragen")
    assert model.texts == []


def test_links_are_fetched_as_given(world, monkeypatch):
    jobs, _, _, _, _, me = world
    seen = []
    monkeypatch.setattr(jobs._imports._fetcher, "fetch_html", lambda url: seen.append(url) or 1 / 0)
    jobs.submit(Source(url=" https://x.example/r?refId=7&b=%20 "), me)
    jobs.submit(Source(url="https://[abc/"), me)  # refused by the fetcher, not a crash here
    jobs.run_next()
    assert seen == ["https://x.example/r?refId=7&b=%20"]


def test_a_refused_source_leaves_no_file(world, monkeypatch):
    jobs, _, blobs, _, _, me = world
    put, calls = blobs.put, []

    def full_disk(data):
        calls.append(data)
        if len(calls) == 2:
            raise OSError
        return put(data)

    monkeypatch.setattr(blobs, "put", full_disk)
    with pytest.raises(OSError):
        jobs.submit(Source(files=[b"p1", b"p2"]), me)
    jobs._imports.model_extractor = None
    with pytest.raises(NotFoundError):
        jobs.submit(Source(text="Suppe"), me)
    assert blobs.data == {} and len(calls) == 2


def test_discarding_brings_the_replaced_draft_back(world):
    jobs, _, blobs, _, _, me = world
    old = jobs.submit(Source(request=REQUEST), me)
    jobs.run_next()
    new = jobs.replace(old.id, lambda r: r, me)
    jobs.run_next()
    jobs.discard(new.id, me)
    assert [j.id for j in jobs.list_open(me)] == [old.id] and len(blobs.data) == 1


def test_a_draft_stays_while_another_job_leads_back_to_it(world):
    jobs, repo, _, model, _, me = world
    old = jobs.submit(Source(request=REQUEST), me)
    jobs.run_next()
    first, second = (jobs.replace(old.id, lambda r: r, me) for _ in range(2))
    jobs.run_next()
    jobs.confirm(first.id, jobs.get(first.id, me).preview.draft, me)
    model.fail = ExtractionFailed()
    jobs.run_next()
    assert jobs.get(second.id, me).job.status is JobStatus.FAILED and jobs.get(old.id, me).preview
    model.fail = None
    jobs.retry(second.id, me)
    jobs.run_next()
    jobs.confirm(second.id, jobs.get(second.id, me).preview.draft, me)
    assert old.id not in repo.jobs


def test_a_retry_starts_counting_crashes_again(world):
    jobs, repo, _, model, _, me = world
    model.fail = ExtractionFailed()
    j = jobs.submit(Source(text="Suppe"), me)
    jobs.run_next()
    jobs.retry(j.id, me)
    repo.claim_next(T0)  # and the worker dies
    jobs.recover()
    assert jobs.get(j.id, me).job.status is JobStatus.QUEUED
