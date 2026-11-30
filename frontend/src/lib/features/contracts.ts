import type { RecipeInput } from '$lib/api';

/**
 * Props the new-recipe form passes to every `recipe.create.sources` contribution.
 * Features never import each other, so this shared contract is the only coupling.
 */
export type CreateSourceProps = {
  /** Fill the form with a draft for review. `imageUrl` is adopted by the server when saving. */
  onprefill: (draft: RecipeInput, imageUrl: string | null) => void;
};
