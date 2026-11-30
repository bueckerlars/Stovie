import { defineFeature } from '../registry';

// Public pages, no nav entry.
export default defineFeature({ id: 'auth', routes: ['/login', '/setup', '/register', '/reset'] });
