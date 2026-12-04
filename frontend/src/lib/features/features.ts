// Feature list. Register a new feature here (one import + one array entry), nowhere else.
import account from './account/manifest';
import auth from './auth/manifest';
import importing from './importing/manifest';
import textImporting from './importing/text-manifest';
import recipes from './recipes/manifest';
import sharing from './sharing/manifest';
import type { Feature } from './registry';

export const features: Feature[] = [recipes, account, auth, importing, textImporting, sharing];
