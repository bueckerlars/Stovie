import { auth } from './auth';
import { system } from './system';

/** One namespace per backend module: `api.auth.login()`, later `api.recipes.list()` */
export const api = { system, auth };

export { ApiError, errorMessage, type ProblemDetails } from './errors';
export { setUnauthorizedHandler } from './client';
export type { Capabilities } from './system';
export type { AuthStatus, RegistrationMode, Role, User } from './auth';
