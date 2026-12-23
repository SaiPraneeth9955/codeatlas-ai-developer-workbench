import assert from "node:assert/strict";
import { test } from "node:test";
import { DeliveryQueue } from "../src/queue.ts";

test("retry queues a failed delivery", () => {
  const queue = new DeliveryQueue();
  assert.equal(queue.enqueue({ attempts: 1, status: "failed" }), true);
  assert.equal(queue.drain().length, 1);
});
