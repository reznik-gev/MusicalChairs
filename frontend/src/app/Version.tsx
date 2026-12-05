import { queryOptions, useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";

import { cn } from "@/lib/utils";

/**
 * The release of Musical Chairs in use, from `GET /version.json`. musical-chairs-web's nginx answers it from
 * MUSICAL_CHAIRS_VERSION when the container starts, so no image has the version built in and a release candidate's
 * images can be promoted to the release unchanged (docs/0161). In `pnpm dev`, Vite answers it (vite.config.ts).
 */
export const versionQuery = queryOptions({
  queryKey: ["version"],
  queryFn: async ({ signal }): Promise<string> => {
    // Absolute, because Node's Request (used by tests) rejects relative URLs.
    const url = new URL("/version.json", globalThis.location?.origin ?? "http://localhost");
    const response = await globalThis.fetch(url, {
      signal,
      headers: { Accept: "application/json" },
    });
    if (!response.ok) throw new Error(`/version.json answered ${response.status}`);
    const body: unknown = await response.json();
    const version = (body as { version?: unknown } | null)?.version;
    if (typeof version !== "string" || !version) throw new Error("/version.json has no version");
    return version;
  },
  // The version changes only with an upgrade, and a page load after it asks again.
  staleTime: Infinity,
  gcTime: Infinity,
});

/** "Musical Chairs 1.0.0": the release in use, muted (docs/0104). Shown in the user menu and at the bottom of the
 * sidebar. Nothing shows until /version.json answers, or if it fails, rather than a wrong version (docs/0161). */
export function Version({ className }: { className?: string }) {
  const { t } = useTranslation();
  const { data: version } = useQuery(versionQuery);
  if (!version) return null;
  return (
    <span className={cn("text-xs text-muted-foreground", className)}>
      {t("app.version", { version })}
    </span>
  );
}
