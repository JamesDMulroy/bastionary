import { getServerSession } from "@/lib/auth/server-session";
import { redirect } from "next/navigation";

export default async function Home() {
  const session = await getServerSession();
  redirect(session ? "/inbox" : "/login");
}
