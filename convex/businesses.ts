import { mutation } from "./_generated/server";
import { v } from "convex/values";

const businessInput = v.object({
  name: v.string(),
  rating: v.optional(v.number()),
  reviews: v.optional(v.number()),
  category: v.optional(v.string()),
  address: v.optional(v.string()),
  phone: v.optional(v.string()),
  website: v.optional(v.string()),
  source: v.optional(v.string()),
  source_url: v.string(),
  scraped_emails: v.optional(v.array(v.string())),
  scraped_phones: v.optional(v.array(v.string())),
  social_urls: v.optional(v.array(v.string())),
  notes: v.optional(v.string()),
});

// Insert or update a single business
export const upsertBusiness = mutation({
  args: businessInput,
  handler: async (ctx, args) => {
    const now = Date.now();

    const existing = await ctx.db
      .query("businesses")
      .withIndex("by_source_url", (q) => q.eq("source_url", args.source_url))
      .unique();

    if (existing) {
      await ctx.db.patch(existing._id, {
        name: args.name,
        rating: args.rating ?? existing.rating,
        reviews: args.reviews ?? existing.reviews,
        category: args.category ?? existing.category,
        address: args.address ?? existing.address,
        phone: args.phone ?? existing.phone,
        website: args.website ?? existing.website,
        scraped_emails: args.scraped_emails ?? existing.scraped_emails,
        scraped_phones: args.scraped_phones ?? existing.scraped_phones,
        social_urls: args.social_urls ?? existing.social_urls,
        updated_at: now,
      });
      return { id: existing._id, status: "updated" as const };
    }

    const id = await ctx.db.insert("businesses", {
      name: args.name,
      rating: args.rating,
      reviews: args.reviews ?? 0,
      category: args.category,
      address: args.address,
      phone: args.phone,
      website: args.website,
      source: args.source ?? "Google Maps",
      source_url: args.source_url,
      updated_at: now,
      scraped_emails: args.scraped_emails ?? [],
      scraped_phones: args.scraped_phones ?? [],
      social_urls: args.social_urls ?? [],
      is_contacted: false,
      is_email_sent: false,
      contact_status: "new",
      is_email_opened: false,
      is_replied: false,
      is_bounced: false,
      is_unsubscribed: false,
      follow_up_count: 0,
      notes: args.notes,
    });

    return { id, status: "inserted" as const };
  },
});

// Batch upsert for scraper outputs (runs atomically)
export const batchUpsertBusinesses = mutation({
  args: {
    businesses: v.array(businessInput),
  },
  handler: async (ctx, { businesses }) => {
    const now = Date.now();
    let inserted = 0;
    let updated = 0;

    for (const item of businesses) {
      const existing = await ctx.db
        .query("businesses")
        .withIndex("by_source_url", (q) => q.eq("source_url", item.source_url))
        .unique();

      if (existing) {
        await ctx.db.patch(existing._id, {
          name: item.name,
          rating: item.rating ?? existing.rating,
          reviews: item.reviews ?? existing.reviews,
          category: item.category ?? existing.category,
          address: item.address ?? existing.address,
          phone: item.phone ?? existing.phone,
          website: item.website ?? existing.website,
          scraped_emails: item.scraped_emails ?? existing.scraped_emails,
          scraped_phones: item.scraped_phones ?? existing.scraped_phones,
          social_urls: item.social_urls ?? existing.social_urls,
          updated_at: now,
        });
        updated++;
      } else {
        await ctx.db.insert("businesses", {
          name: item.name,
          rating: item.rating,
          reviews: item.reviews ?? 0,
          category: item.category,
          address: item.address,
          phone: item.phone,
          website: item.website,
          source: item.source ?? "Google Maps",
          source_url: item.source_url,
          updated_at: now,
          scraped_emails: item.scraped_emails ?? [],
          scraped_phones: item.scraped_phones ?? [],
          social_urls: item.social_urls ?? [],
          is_contacted: false,
          is_email_sent: false,
          contact_status: "new",
          is_email_opened: false,
          is_replied: false,
          is_bounced: false,
          is_unsubscribed: false,
          follow_up_count: 0,
          notes: item.notes,
        });
        inserted++;
      }
    }

    return { inserted, updated, total: businesses.length };
  },
});