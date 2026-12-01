import { defineSchema, defineTable } from "convex/server";
import { v } from "convex/values";

export default defineSchema({
  businesses: defineTable({
    name: v.string(),
    rating: v.optional(v.number()),
    reviews: v.number(),
    category: v.optional(v.string()),
    address: v.optional(v.string()),
    phone: v.optional(v.string()),
    website: v.optional(v.string()),
    source: v.string(),
    source_url: v.string(),
    updated_at: v.number(),

    // Scraped arrays (replaces jsonb)
    scraped_emails: v.array(v.string()),
    scraped_phones: v.array(v.string()),
    social_urls: v.array(v.string()),

    // Outreach & CRM tracking
    is_contacted: v.boolean(),
    is_email_sent: v.boolean(),
    contact_status: v.string(),
    contacted_via: v.optional(v.string()),
    email_sent_to: v.optional(v.string()),
    email_sent_at: v.optional(v.number()),
    last_contacted_at: v.optional(v.number()),
    is_email_opened: v.boolean(),
    email_opened_at: v.optional(v.number()),
    is_replied: v.boolean(),
    is_bounced: v.boolean(),
    is_unsubscribed: v.boolean(),
    follow_up_count: v.number(),
    next_follow_up_at: v.optional(v.number()),
    notes: v.optional(v.string()),
  })
    .index("by_source_url", ["source_url"])
    .index("by_category", ["category"])
    .index("by_outreach_queue", [
      "is_email_sent",
      "is_contacted",
      "contact_status",
    ])
    .index("by_next_follow_up", ["next_follow_up_at"]),
});