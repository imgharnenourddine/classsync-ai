import { ClassDetail } from "@/features/classrooms/classes";

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <ClassDetail key={id} id={id} />;
}
