import type { Config } from "@netlify/functions";
import { db } from "../../db/index.js";
import { contactSubmissions } from "../../db/schema.js";

export default async (req: Request) => {
  if (req.method !== "POST") {
    return new Response("Method not allowed", { status: 405 });
  }

  let name: string, email: string, message: string;
  try {
    ({ name, email, message } = await req.json());
  } catch {
    return Response.json({ error: "Invalid request body" }, { status: 400 });
  }

  if (!name?.trim() || !email?.trim() || !message?.trim()) {
    return Response.json({ error: "All fields are required" }, { status: 400 });
  }

  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  if (!emailRegex.test(email.trim())) {
    return Response.json({ error: "Invalid email address" }, { status: 400 });
  }

  const [submission] = await db
    .insert(contactSubmissions)
    .values({ name: name.trim(), email: email.trim(), message: message.trim() })
    .returning();

  return Response.json({ success: true, id: submission.id }, { status: 201 });
};

export const config: Config = {
  path: "/api/contact",
};
