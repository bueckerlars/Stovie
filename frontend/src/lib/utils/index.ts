import { clsx, type ClassValue } from 'clsx';
import { extendTailwindMerge } from 'tailwind-merge';

// Teach tailwind-merge our token based type scale (text-h1 ...) so it is not mistaken for a colour.
const twMerge = extendTailwindMerge({
  extend: {
    classGroups: {
      'font-size': [
        {
          text: [
            'display',
            'h1',
            'h2',
            'h3',
            'cook',
            'body-lg',
            'body',
            'body-sm',
            'label',
            'caption',
            'mono'
          ]
        }
      ]
    }
  }
});

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export type WithElementRef<T, U extends HTMLElement = HTMLElement> = T & { ref?: U | null };

export { describeUserAgent, formatDateTime, relativeTime } from './time';
export { aiUsageLabel } from './ai-limit';
