import { errorMessage } from '$lib/api';

/** Pending/error state around one async submit. `run` throwing shows its German message. */
export function formAction(run: () => Promise<void>) {
  let pending = $state(false);
  let error = $state('');
  return {
    get pending() {
      return pending;
    },
    get error() {
      return error;
    },
    async submit() {
      pending = true;
      error = '';
      try {
        await run();
      } catch (e) {
        error = errorMessage(e);
      } finally {
        pending = false;
      }
    }
  };
}
