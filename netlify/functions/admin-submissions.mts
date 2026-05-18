import type { Config } from "@netlify/functions";
import { getUser } from "@netlify/identity";
import { db } from "../../db/index.js";
import { contactSubmissions } from "../../db/schema.js";
import { desc } from "drizzle-orm";

export default async (req: Request) => {
  if (req.method !== "GET") {
    return new Response("Method not allowed", { status: 405 });
  }

  const user = await getUser();
  if (!user) {
    return new Response("Unauthorized", { status: 401 });
  }

  const roles: string[] = (user.app_metadata as { roles?: string[] })?.roles ?? [];
  if (!roles.includes("admin")) {
    return new Response("Forbidden", { status: 403 });
  }

  const submissions = await db
    .select()
    .from(contactSubmissions)
    .orderBy(desc(contactSubmissions.createdAt));

  return Response.json(submissions);
};

export const config: Config = {
  path: "/api/admin/submissions",
};
