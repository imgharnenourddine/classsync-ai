import { Workspace } from "@/features/classrooms/workspace";
import { DiscoveryPractice } from "@/features/lectures/discovery-practice";

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <Workspace role="student"><DiscoveryPractice key={id} id={id} /></Workspace>;
}
