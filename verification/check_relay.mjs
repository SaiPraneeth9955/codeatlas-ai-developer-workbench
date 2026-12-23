import assert from 'node:assert/strict'
import { test } from 'node:test'
import { canRetry } from '/source/src/retry.ts'
import { DeliveryQueue } from '/source/src/queue.ts'
import { retryDelivery } from '/source/src/routes.ts'

test('the final allowed retry remains eligible', () => {
  assert.equal(canRetry({status:'failed', attempts:2}), true)
})

test('three attempts exhaust the retry budget', () => {
  const queue = new DeliveryQueue()
  assert.equal(retryDelivery(queue, {status:'failed', attempts:3}), 409)
  assert.equal(queue.drain().length, 0)
})

test('route validates input and drains accepted retries', () => {
  const queue = new DeliveryQueue()
  assert.equal(retryDelivery(queue, {status:'failed', attempts:-1}), 400)
  assert.equal(retryDelivery(queue, {status:'failed', attempts:1}), 202)
  assert.equal(queue.drain().length, 1)
})
