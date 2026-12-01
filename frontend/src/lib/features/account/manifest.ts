import { defineFeature } from '../registry';

export default defineFeature({
  id: 'account',
  routes: ['/haushalt'],
  nav: [
    {
      label: 'Haushalt & Konto',
      shortLabel: 'Konto',
      icon: 'users',
      href: '/haushalt',
      order: 90,
      section: 'account'
    }
  ]
});
