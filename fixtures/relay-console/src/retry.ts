export interface Delivery {
  attempts: number;
  status: "delivered" | "waiting" | "failed";
}

export function canRetry(delivery: Delivery, maxAttempts = 3): boolean {
  return delivery.status === "failed" && delivery.attempts <= maxAttempts;
}
