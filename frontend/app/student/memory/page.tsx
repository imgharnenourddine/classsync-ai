import { Workspace } from "@/features/classrooms/workspace";
import { LearningMemory } from "@/features/classrooms/learning-memory";

export default function Page() {
  return <Workspace role="student"><LearningMemory /></Workspace>;
}
