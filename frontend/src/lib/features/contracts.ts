/** What one feature hands to another without importing it. */

let pantry: string[] | null = null;

/** Ingredients for the "Mit KI erfinden" dialog, which takes them when the collection page opens. */
export const handOverPantry = (names: string[]) => {
  pantry = names;
};

export function takePantry(): string[] | null {
  const names = pantry;
  pantry = null;
  return names;
}
