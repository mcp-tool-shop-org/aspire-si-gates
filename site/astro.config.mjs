// @ts-check
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import tailwindcss from '@tailwindcss/vite';

// https://astro.build/config
export default defineConfig({
  site: 'https://mcp-tool-shop-org.github.io',
  base: '/aspire-si-gates',
  integrations: [
    starlight({
      title: 'aspire-si-gates',
      description: 'Validation gates for role-training datasets',
      disable404Route: true,
      head: [{
        tag: 'script',
        content: `document.addEventListener('DOMContentLoaded', () => {
          const observer = new ResizeObserver(entries => {
            for (const { target } of entries) {
              if (target.scrollWidth > target.clientWidth) target.tabIndex = 0;
              else target.removeAttribute('tabindex');
            }
          });
          for (const el of document.querySelectorAll('main pre, main table')) observer.observe(el);
        });`,
      }],
      social: [
        { icon: 'github', label: 'GitHub', href: 'https://github.com/mcp-tool-shop-org/aspire-si-gates' },
      ],
      sidebar: [
        {
          label: 'Handbook',
          items: [{ autogenerate: { directory: 'handbook' } }],
        },
      ],
      customCss: ['./src/styles/starlight-custom.css'],
    }),
  ],
  vite: {
    plugins: [{
      name: 'starlight-search-shortcut',
      enforce: 'pre',
      transform(source, id) {
        if (!id.replaceAll('\\', '/').endsWith('/components/Search.astro')) return;
        // The button already advertises the shortcut via aria-keyshortcuts.
        return source.replace(/<kbd(?![^>]*aria-hidden)/, '<kbd aria-hidden="true"');
      },
    }, tailwindcss()],
  },
});
