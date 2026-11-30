import { admin } from './admin';
import { auth } from './auth';
import { me } from './me';
import { system } from './system';

/** One namespace per backend module: `api.auth.login()`, later `api.recipes.list()` */
export const api = { system, auth, me, admin };

export { ApiError, errorMessage, type ProblemDetails } from './errors';
export { setUnauthorizedHandler } from './client';
export type { Capabilities } from './system';
export type { AuthStatus, RegistrationMode, Role, User } from './auth';
export type { DeviceSession } from './me';
export type { AuditEntry, CreatedInvite, Invite, Page, ResetLink } from './admin';
