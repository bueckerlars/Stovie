// Feature list. Register a new feature here (one import + one array entry), nowhere else.
import account from './account/manifest';
import auth from './auth/manifest';
import type { Feature } from './registry';

export const features: Feature[] = [account, auth];
