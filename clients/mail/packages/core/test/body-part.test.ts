import { describe, expect, it } from "vitest";
import { bodyPartForCreate } from "../src/jmap/body-part";

describe("bodyPartForCreate", () => {
  it("sends only partId and type, which Stalwart accepts on Email/set create", () => {
    // Stalwart answers invalidProperties "Headers have to be set individually"
    // when a created part carries headers, even null.
    expect(bodyPartForCreate("text1", "text/plain")).toStrictEqual({ partId: "text1", type: "text/plain" });
    expect(Object.keys(bodyPartForCreate("html1", "text/html")).sort()).toEqual(["partId", "type"]);
  });
});
