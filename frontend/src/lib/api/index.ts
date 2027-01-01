import { admin } from './admin';
import { auth } from './auth';
import { discovery } from './discovery';
import { exporting } from './exporting';
import { importing } from './importing';
import { ingredients } from './ingredients';
import { me } from './me';
import { recipes } from './recipes';
import { shares } from './shares';
import { shopping } from './shopping';
import { system } from './system';
import { tokens } from './tokens';

/** One namespace per backend module: `api.auth.login()`, later `api.recipes.list()` */
export const api = {
  system,
  auth,
  me,
  admin,
  recipes,
  ingredients,
  discovery,
  importing,
  exporting,
  shares,
  shopping,
  tokens
};

export { ApiError, errorMessage, type ProblemDetails } from './errors';
export { setUnauthorizedHandler } from './client';
export type { Capabilities } from './system';
export type { AuthStatus, RegistrationMode, Role, User } from './auth';
export type { DeviceSession, Passkey } from './me';
export type { ApiToken, ApiTokenList, McpScope } from './tokens';
export type {
  AiLimits,
  AiUserUsage,
  AuditEntry,
  CreatedInvite,
  Invite,
  Page,
  ResetLink
} from './admin';
export type {
  IngredientLine,
  Recipe,
  RecipeImage,
  RecipeInput,
  RecipeListItem,
  RecipeQuery,
  RecipeScope,
  Visibility,
  RecipeSort,
  RecipeVersion,
  RecipeVersionContent,
  ScaledLine,
  StepIngredients
} from './recipes';
export type {
  AiUsage,
  GenerateRequest,
  ImportInput,
  ImportJob,
  ImportJobDetail,
  ImportSource,
  ImportStatus
} from './importing';
export type { IngredientMapping, PantryHit, PantrySearch, PantrySubstitute } from './discovery';
export type {
  BringAccount,
  BringConnection,
  BringList,
  ShoppingItem,
  ShoppingLine
} from './shopping';
export type { ParsedIngredient } from './ingredients';
export type { Share, ShareInput, ShareKind, SharedRecipe, SharedView } from './shares';
