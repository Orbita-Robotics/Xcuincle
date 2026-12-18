import { describe, expect, it, vi } from "vitest";
import { ApiError } from "../api/client";
import { voiceUi as t } from "../i18n/es";
import { handleTranscript } from "./voice";

describe("handleTranscript", () => {
  it("reports a match", async () => {
    const send = vi.fn().mockResolvedValue({ matched: true, trigger_id: "t2" });
    expect(await handleTranscript("dame la pata", send)).toBe(t.matched);
    expect(send).toHaveBeenCalledWith("dame la pata");
  });
  it("reports no match", async () => {
    expect(await handleTranscript("hola", vi.fn().mockResolvedValue({ matched: false }))).toBe(t.notMatched);
  });
  it("explains when voice mode is off or the robot is busy", async () => {
    const off = vi.fn().mockRejectedValue(new ApiError(409, { code: "voice_off" }));
    const busy = vi.fn().mockRejectedValue(new ApiError(409, { code: "busy" }));
    expect(await handleTranscript("x", off)).toBe(t.voiceOff);
    expect(await handleTranscript("x", busy)).toBe(t.busy);
  });
});
