"use client";

interface ProjectCardProps {
  name: string;
  totalTasks: number;
  doneTasks: number;
}

export function ProjectCard({ name, totalTasks, doneTasks }: ProjectCardProps) {
  const progress = totalTasks > 0 ? (doneTasks / totalTasks) * 100 : 0;

  return (
    <div className="border border-gray-200 rounded-xl p-4 hover:shadow-sm transition">
      <h3 className="text-sm font-semibold text-gray-900">{name}</h3>
      <p className="text-xs text-gray-500 mt-1">
        {doneTasks}/{totalTasks} actions done
      </p>
      <div className="mt-3 h-1.5 bg-gray-100 rounded-full overflow-hidden">
        <div
          className="h-full bg-blue-500 rounded-full transition-all"
          style={{ width: `${progress}%` }}
        />
      </div>
    </div>
  );
}
