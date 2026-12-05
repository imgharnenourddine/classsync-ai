import assert from "node:assert/strict";
import test from "node:test";
import { ApiError, createApi } from "../services/api.ts";

test("protected requests carry the current bearer token and expire on 401", async (t) => {
  let expired = false;
  t.mock.method(globalThis, "fetch", async (url, init) => {
    assert.equal(url, "http://classsync.test/api/v1/users/me");
    assert.equal(init.headers.get("Authorization"), "Bearer synthetic-token");
    return Response.json({ error: { message: "Session expired." } }, { status: 401 });
  });
  const api = createApi("http://classsync.test/api/v1/", "synthetic-token", () => { expired = true; });
  await assert.rejects(api.json("/users/me"), new ApiError(401, "Session expired."));
  assert.equal(expired, true);
});

test("a forbidden private download surfaces the denial without expiring the session", async (t) => {
  t.mock.method(globalThis, "fetch", async () => Response.json({ error: { message: "Forbidden." } }, { status: 403 }));
  const api = createApi("http://classsync.test/api/v1", "synthetic-token", () => assert.fail("Session should remain active"));
  await assert.rejects(api.file("/resources/example/download"), new ApiError(403, "Forbidden."));
});

test("class lists read all pages", async (t) => {
  const offsets = [];
  t.mock.method(globalThis, "fetch", async (url) => {
    const offset = Number(new URL(url).searchParams.get("offset"));
    offsets.push(offset);
    return Response.json({ items: [offset], total: 2 });
  });
  assert.deepEqual(await createApi("http://classsync.test/api/v1").list("/classes"), [0, 1]);
  assert.deepEqual(offsets, [0, 1]);
});

test("multipart uploads let the browser set the content boundary", async (t) => {
  t.mock.method(globalThis, "fetch", async (_, init) => {
    assert.equal(init.headers.get("Content-Type"), null);
    assert.equal(init.body.get("title"), "Synthetic material");
    return Response.json({ status: "pending" }, { status: 201 });
  });
  const fields = new FormData();
  fields.set("title", "Synthetic material");
  assert.deepEqual(await createApi("http://classsync.test/api/v1").post("/classes/example/resources", fields), { status: "pending" });
});
