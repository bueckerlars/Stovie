"""The fixed module list. Add a module here (dependencies may be listed in any order)."""

from stovie.modules.ai.module import AiModule
from stovie.modules.discovery.module import DiscoveryModule
from stovie.modules.identity.module import IdentityModule
from stovie.modules.importing.module import ImportingModule
from stovie.modules.ingredients.module import module as ingredients_module
from stovie.modules.mcp_server.module import McpModule
from stovie.modules.recipes.module import RecipesModule
from stovie.modules.shopping.module import ShoppingModule
from stovie.platform.kernel.module import Module

MODULES: list[Module] = [
    IdentityModule(),
    ingredients_module,
    RecipesModule(),
    ImportingModule(),
    McpModule(),
    AiModule(),
    DiscoveryModule(),
    ShoppingModule(),
]
