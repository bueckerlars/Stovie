// Feature list. Register a new feature here (one import + one array entry), nowhere else.
import account from './account/manifest';
import auth from './auth/manifest';
import discovery from './discovery/manifest';
import importing from './importing/manifest';
import aiImporting from './importing/ai-manifest';
import generating from './importing/generate-manifest';
import imageImporting from './importing/image-manifest';
import pdfImporting from './importing/pdf-manifest';
import recipes from './recipes/manifest';
import sharing from './sharing/manifest';
import shopping from './shopping/manifest';
import type { Feature } from './registry';

export const features: Feature[] = [
  recipes,
  discovery,
  account,
  auth,
  importing,
  aiImporting,
  generating,
  imageImporting,
  pdfImporting,
  sharing,
  shopping
];
