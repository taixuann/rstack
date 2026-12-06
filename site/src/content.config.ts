import { defineCollection } from 'astro:content';
import { z } from 'astro/zod';
import { docsLoader } from '@astrojs/starlight/loaders';
import { docsSchema } from '@astrojs/starlight/schema';

export const collections = {
  docs: defineCollection({
    loader: docsLoader(),
    schema: docsSchema({
      extend: z.object({
        source: z.string().optional(), commit: z.string().optional(), phase: z.string().optional(), gates: z.array(z.string()).optional(),
        steps: z.array(z.object({ label: z.string(), items: z.array(z.object({ n: z.string(), name: z.string(), id: z.string(), checkpoint: z.boolean() })) })).optional(),
        usedBy: z.array(z.string()).optional(), general: z.boolean().optional(),
      }),
    }),
  }),
};
