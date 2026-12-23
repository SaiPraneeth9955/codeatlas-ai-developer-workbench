import { canRetry, type Delivery } from "./retry.ts";

export class DeliveryQueue {
  private readonly pending: Delivery[] = [];

  enqueue(delivery: Delivery): boolean {
    if (!canRetry(delivery)) return false;
    this.pending.push(delivery);
    return true;
  }

  drain(): Delivery[] {
    return this.pending.splice(0);
  }
}
