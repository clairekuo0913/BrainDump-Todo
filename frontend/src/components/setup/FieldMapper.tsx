"use client";

interface FieldMapperProps {
  propertyNames: string[];
  mapping: Record<string, string>;
  onChange: (mapping: Record<string, string>) => void;
}

const INTERNAL_FIELDS = [
  { key: "name", label: "Name", required: true },
  { key: "gtd_type", label: "GTD Type", required: true },
  { key: "status", label: "Status", required: true },
  { key: "due_date", label: "Due Date", required: false },
  { key: "project", label: "Project", required: false },
  { key: "context", label: "Context", required: false },
  { key: "notes", label: "Notes", required: false },
];

export function FieldMapper({ propertyNames, mapping, onChange }: FieldMapperProps) {
  const handleChange = (internalKey: string, notionName: string) => {
    onChange({ ...mapping, [internalKey]: notionName });
  };

  return (
    <div className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-gray-900">Map Fields</h2>
      <p className="mt-1 text-sm text-gray-500">
        Map your internal fields to Notion database properties.
      </p>
      <div className="mt-4 space-y-3">
        {INTERNAL_FIELDS.map((field) => (
          <div key={field.key} className="flex items-center gap-4">
            <label className="w-32 text-sm font-medium text-gray-700">
              {field.label}
              {field.required && <span className="text-red-500 ml-0.5">*</span>}
            </label>
            {propertyNames.length > 0 ? (
              <select
                value={mapping[field.key] || ""}
                onChange={(e) => handleChange(field.key, e.target.value)}
                className="flex-1 rounded-md border border-gray-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
              >
                <option value="">-- Select property --</option>
                {propertyNames.map((name) => (
                  <option key={name} value={name}>
                    {name}
                  </option>
                ))}
              </select>
            ) : (
              <input
                type="text"
                value={mapping[field.key] || ""}
                onChange={(e) => handleChange(field.key, e.target.value)}
                placeholder="Notion property name"
                className="flex-1 rounded-md border border-gray-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
              />
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
