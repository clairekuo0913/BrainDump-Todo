"use client";

import { useTasks } from "@/hooks/useTasks";
import { ProjectCard } from "./ProjectCard";

export function ProjectList() {
  const { tasks, isLoading } = useTasks("project");
  const { tasks: allTasks } = useTasks();

  if (isLoading) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 p-4">
        {[1, 2].map((i) => (
          <div key={i} className="h-24 bg-gray-100 rounded-xl animate-pulse" />
        ))}
      </div>
    );
  }

  // Group tasks by project name
  const projectMap = new Map<string, { total: number; done: number }>();
  for (const task of tasks) {
    const name = task.title || "Unnamed Project";
    if (!projectMap.has(name)) {
      projectMap.set(name, { total: 0, done: 0 });
    }
  }
  // Count next actions per project
  for (const task of allTasks) {
    if (task.project && projectMap.has(task.project)) {
      const p = projectMap.get(task.project)!;
      p.total++;
      if (task.status === "done") p.done++;
    }
  }

  if (projectMap.size === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-12 text-gray-400">
        <p className="text-sm">No projects yet</p>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-4 p-4">
      {Array.from(projectMap.entries()).map(([name, { total, done }]) => (
        <ProjectCard key={name} name={name} totalTasks={total} doneTasks={done} />
      ))}
    </div>
  );
}
