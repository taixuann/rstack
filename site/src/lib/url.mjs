// Site-relative link that respects the deploy base (SITE_BASE).
const base = import.meta.env.BASE_URL.replace(/\/$/, '');
export const to = path => `${base}/${path}`;
