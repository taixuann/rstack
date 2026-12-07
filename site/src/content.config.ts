import { defineCollection } from 'astro:content';
import { z } from 'astro/zod';
import { docsLoader } from '@astrojs/starlight/loaders';
import { docsSchema } from '@astrojs/starlight/schema';

const item = z.object({ name: z.string(), href: z.string().optional(), optional: z.boolean().optional() });

export const collections = {
  docs: defineCollection({
    loader: docsLoader(),
    schema: docsSchema({
      extend: z.object({
        source: z.string().optional(), commit: z.string().optional(), phase: z.string().optional(), gates: z.array(z.string()).optional(),
        steps: z.array(z.object({ label: z.string(), items: z.array(z.object({ n: z.string(), name: z.string(), id: z.string(), checkpoint: z.boolean() })) })).optional(),
        usedBy: z.array(z.string()).optional(), general: z.boolean().optional(), list: z.boolean().optional(),
        card: z.object({
          runsIn: z.array(z.string()),
          uses: z.object({ skills: z.array(item), principles: z.array(item) }).optional(),
          checks: z.array(z.string()).optional(), doneWhen: z.string().optional(), reply: z.string().optional(),
        }).optional(),
      }),
    }),
  }),
};
