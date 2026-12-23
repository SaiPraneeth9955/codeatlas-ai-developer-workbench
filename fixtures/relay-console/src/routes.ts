import { DeliveryQueue } from "./queue.ts";
import type { Delivery } from "./retry.ts";

export function retryDelivery(queue: DeliveryQueue, delivery: Delivery): number {
  if (delivery.attempts < 0 || !Number.isInteger(delivery.attempts)) return 400;
  return queue.enqueue(delivery) ? 202 : 409;
}
