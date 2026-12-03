// @vitest-environment jsdom
/** The editor's letter keys with a Hebrew keyboard: the key pressed counts, not the letter it
 *  types (docs/0159). */
import { act, cleanup, fireEvent, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { shortcutKey } from "@/editor/useEditorKeys";
import i18n from "@/i18n";
import { spyChangesets } from "@/test/editorStubs";
import { clickOnPlan } from "@/test/planPointer";
import { renderApp } from "@/test/renderApp";

afterEach(async () => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
  await act(() => i18n.changeLanguage("en"));
});

// Floor 3's draft: wall w1 from (0, 0) to (8000, 0), and desk d1 (160 × 80 cm) at (2000, 1000).
const DESK_D1: [number, number] = [2000, 1000];

/** Keys of a Hebrew keyboard: `key` is what it types, `code` is the key. */
const HEBREW_R = { key: "ר", code: "KeyR" };
const HEBREW_W = { key: "'", code: "KeyW" };
const HEBREW_Z = { key: "ז", code: "KeyZ" };

/** Press a key of a Hebrew keyboard. */
function pressHebrew(hebrewKey: { key: string; code: string }, init: KeyboardEventInit = {}) {
  fireEvent.keyDown(document.body, { ...hebrewKey, ...init });
}

describe("shortcutKey (docs/0159)", () => {
  it("keeps a Latin letter, so other Latin layouts work as before", () => {
    expect(shortcutKey({ key: "r", code: "KeyR" })).toBe("r");
    expect(shortcutKey({ key: "R", code: "KeyR" })).toBe("R");
    // AZERTY: the key in QWERTY's W place types Z, and means Z.
    expect(shortcutKey({ key: "z", code: "KeyW" })).toBe("z");
  });

  it("turns anything else typed on a letter key into that key's Latin letter", () => {
    expect(shortcutKey(HEBREW_R)).toBe("r");
    expect(shortcutKey(HEBREW_W)).toBe("w");
    expect(shortcutKey(HEBREW_Z)).toBe("z");
  });

  it("leaves other keys alone", () => {
    expect(shortcutKey({ key: "?", code: "Slash" })).toBe("?");
    expect(shortcutKey({ key: "3", code: "Digit3" })).toBe("3");
    expect(shortcutKey({ key: "Escape", code: "Escape" })).toBe("Escape");
  });
});

describe("the editor with a Hebrew keyboard (docs/0159)", () => {
  it("W's key picks the Wall tool, though it types '", async () => {
    const { routes } = spyChangesets();
    await renderApp("/floors/f3/edit", routes);
    await screen.findByText("Draft 3 · Saved");
    pressHebrew(HEBREW_W);
    expect(screen.getByRole("button", { name: "Wall" })).toHaveAttribute("aria-pressed", "true");
  });

  it("R's key turns the selected desk, and Ctrl with Z's key undoes it", async () => {
    const { routes, changesets } = spyChangesets();
    await renderApp("/floors/f3/edit", routes);
    await screen.findByText("Draft 3 · Saved");
    clickOnPlan(DESK_D1);
    pressHebrew(HEBREW_R);
    await waitFor(() => expect(changesets).toHaveLength(1), { timeout: 3000 });
    expect(changesets[0]!.ops[0]).toMatchObject({
      kind: "object",
      id: "d1",
      data: { rotation_ddeg: 900 },
    });
    expect(await screen.findByText("Draft 3 · Saved")).toBeVisible();

    pressHebrew(HEBREW_Z, { ctrlKey: true });
    await waitFor(() => expect(changesets).toHaveLength(2), { timeout: 3000 });
    expect(changesets[1]!.ops[0]).toMatchObject({ id: "d1", data: { rotation_ddeg: 0 } });
  });
});
