"use client";

import { Suspense, useState, useEffect, useCallback } from "react";
import { useSession } from "next-auth/react";
import { useRouter, useSearchParams } from "next/navigation";
import { apiFetch } from "@/lib/api";
import { NotionConnect } from "@/components/setup/NotionConnect";
import { FieldMapper } from "@/components/setup/FieldMapper";

interface NotionDatabase {
  id: string;
  title: string;
}

function SetupContent() {
  const { data: session, status } = useSession();
  const router = useRouter();
  const searchParams = useSearchParams();

  const [step, setStep] = useState(1);
  const [notionConnected, setNotionConnected] = useState(false);
  const [databases, setDatabases] = useState<NotionDatabase[]>([]);
  const [selectedDb, setSelectedDb] = useState("");
  const [propertyNames, setPropertyNames] = useState<string[]>([]);
  const [fieldMapping, setFieldMapping] = useState<Record<string, string>>({
    name: "",
    gtd_type: "",
    status: "",
    due_date: "",
    project: "",
    context: "",
    notes: "",
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const token = session?.backendToken;

  // Detect Notion connection from callback redirect
  useEffect(() => {
    if (searchParams.get("notion") === "connected") {
      setNotionConnected(true);
      setStep(2);
    }
  }, [searchParams]);

  // Check if Notion is already connected
  useEffect(() => {
    if (session?.hasNotion) {
      setNotionConnected(true);
      if (step === 1) setStep(2);
    }
  }, [session, step]);

  // Fetch databases when reaching step 2
  const fetchDatabases = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    setError(null);
    try {
      const dbs = await apiFetch<NotionDatabase[]>("/api/notion/databases", { token });
      setDatabases(dbs);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to fetch databases");
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    if (step === 2 && token) {
      fetchDatabases();
    }
  }, [step, token, fetchDatabases]);

  const handleSelectDatabase = (dbId: string) => {
    setSelectedDb(dbId);
    setPropertyNames([]);
    setStep(3);
  };

  const handleSubmit = async () => {
    if (!token) return;

    const requiredFields = ["name", "gtd_type", "status"];
    const missing = requiredFields.filter((f) => !fieldMapping[f]);
    if (missing.length > 0) {
      setError(`Please map required fields: ${missing.join(", ")}`);
      return;
    }

    setLoading(true);
    setError(null);
    try {
      await apiFetch("/api/notion/setup", {
        token,
        method: "POST",
        body: JSON.stringify({
          database_id: selectedDb,
          field_mapping: fieldMapping,
        }),
      });
      router.push("/inbox");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Setup failed");
    } finally {
      setLoading(false);
    }
  };

  if (status === "loading") {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <p className="text-gray-500">Loading...</p>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50 px-4 py-12">
      <div className="mx-auto max-w-2xl">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Integrations</h1>
            <p className="mt-1 text-gray-500">
              Optionally connect Notion to sync your tasks.
            </p>
          </div>
          <button
            onClick={() => router.push("/inbox")}
            className="rounded-md border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50 transition-colors"
          >
            Skip for now
          </button>
        </div>

        {/* Step indicators */}
        <div className="mt-8 flex items-center gap-2">
          {[1, 2, 3].map((s) => (
            <div
              key={s}
              className={`flex h-8 w-8 items-center justify-center rounded-full text-sm font-medium ${
                s === step
                  ? "bg-blue-600 text-white"
                  : s < step
                    ? "bg-green-500 text-white"
                    : "bg-gray-200 text-gray-500"
              }`}
            >
              {s < step ? (
                <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                </svg>
              ) : (
                s
              )}
            </div>
          ))}
          <span className="ml-3 text-sm text-gray-500">
            {step === 1 && "Connect Notion"}
            {step === 2 && "Select Database"}
            {step === 3 && "Map Fields"}
          </span>
        </div>

        {error && (
          <div className="mt-4 rounded-md bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <div className="mt-6 space-y-6">
          {/* Step 1: Connect Notion */}
          {step === 1 && token && (
            <NotionConnect isConnected={notionConnected} backendToken={token} />
          )}

          {/* Step 2: Select Database */}
          {step === 2 && (
            <div className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
              <h2 className="text-lg font-semibold text-gray-900">Select Database</h2>
              <p className="mt-1 text-sm text-gray-500">
                Choose the Notion database to use for your tasks.
              </p>
              {loading ? (
                <p className="mt-4 text-sm text-gray-500">Loading databases...</p>
              ) : databases.length === 0 ? (
                <p className="mt-4 text-sm text-gray-500">
                  No databases found. Make sure your Notion integration has access to at least one database.
                </p>
              ) : (
                <div className="mt-4 space-y-2">
                  {databases.map((db) => (
                    <button
                      key={db.id}
                      onClick={() => handleSelectDatabase(db.id)}
                      className={`w-full rounded-md border px-4 py-3 text-left text-sm transition-colors hover:bg-gray-50 ${
                        selectedDb === db.id
                          ? "border-blue-500 bg-blue-50"
                          : "border-gray-200"
                      }`}
                    >
                      {db.title}
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Step 3: Field Mapping */}
          {step === 3 && (
            <>
              <FieldMapper
                propertyNames={propertyNames}
                mapping={fieldMapping}
                onChange={setFieldMapping}
              />
              <p className="text-xs text-gray-500">
                Type the exact Notion property names for each field. Required fields are marked with *.
              </p>
              <button
                onClick={handleSubmit}
                disabled={loading}
                className="w-full rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50 transition-colors"
              >
                {loading ? "Saving..." : "Complete Setup"}
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

export default function SetupPage() {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center">
          <p className="text-gray-500">Loading...</p>
        </div>
      }
    >
      <SetupContent />
    </Suspense>
  );
}
