# MOCK-STRATEGY
================

## Why Mock

- When developing code, it's often easier and faster to use mock data rather than calling a real service.
- This helps isolate the logic of your code from the external dependencies.
- It also reduces the risk of errors caused by external services being down or slow.
- It enables faster testing and debugging.

## Types of Mock

- **Unit testing**: mock individual functions or components.
- **Integration testing**: mock external services, but not real hardware.
- **Mocking libraries**: libraries like Jest, Moq, etc.

## When to Mock

- **Network calls**: mock when making network calls to external services.
  - Use a service that returns fake data.
- **Time-dependent operations**: mock when working with time-dependent APIs like dates, times, and clocks.
  - Use a fake clock or time.
- **External services**: mock when calling external services directly.

## When Not to Mock

- **Database interactions**: avoid mocking when interacting with a local database.
- **Real hardware interactions**: avoid mocking when interacting with real hardware.
- **External services not yet built out**: avoid mocking when services are still under development.
- **Non-deterministic behavior**: avoid mocking when dealing with non-deterministic behavior.

## How to Mock

- **Service layer**: define a service layer that abstracts the external behavior.
- **Mocking library**: use a mocking library like jest, moq, etc.
- **Service class**: create a service class that returns fake data.
- **Fake clock**: use a fake clock to control time-dependent behavior.
- **Test data**: create test data to validate the behavior of the code.

## Fake Clocks

- **Jest clock**: use `useFakeClock()` from Jest.
- **Sinon fake clock**: use `clock` from Sinon.
- **Fake date and time**: use a fake date and time library like `moment` from npm.
- **Clock factory**: create a factory to generate different clocks for different tests.

## Example

```bash
// myService.js
import { getSomeData } from 'externalService';
import clock from 'clock';

export class MyService {
  async getData() {
    const data = await getSomeData();
    return data;
  }
}

// myService.test.js
import myService from './myService';
import { useFakeClock } from 'jest';

beforeEach(() => {
  useFakeClock('2022-01-01 12:00:00');
});

it('should return correct data', async () => {
  const data = await myService.getData();
  expect(data).toBe('some fake data');
});

```bash
// fakeClock.js
import clock from 'clock';

export function fakeClock(date) {
  return clock.setLocalTime(date);
}
