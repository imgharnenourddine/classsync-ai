# Cross-domain PDR examples

These are illustrative session sketches, not empirical evidence. In a live session, show the opening scenario first and wait for the learner.

## 1. Software engineering — repeated payment requests

Opening: A mobile app sometimes loses connectivity after a customer presses Pay. The app cannot tell whether the payment went through. Users retry, and a few are charged twice. What system behavior would you design?

Possible learner idea: Check whether the user paid before processing another request.

Meaningful challenge: What if two retry requests reach different servers at nearly the same moment, before either sees the other's result?

Possible revision: Give each intended payment a stable request identifier and ensure the processing system recognizes repeats.

Reveal: Idempotency, deduplication, uniqueness constraints, transactional boundaries and the distinction between at-most-once behavior and actual business guarantees. Recognize that a carefully designed unique-ID solution is not a failure merely because it uses different vocabulary.

Transfer: Apply the same reasoning to retrying a ticket reservation.

## 2. Science — comparing plant growth

Opening: Two classrooms want to find out whether a different light schedule changes seedling growth. They have limited time and materials. How should they compare the outcomes?

Possible learner idea: Put one group near a window and one in a darker room, then measure height.

Meaningful challenge: The rooms also differ in temperature and watering patterns. What could you conclude from the results?

Possible revision: Control other relevant conditions, assign plants fairly, measure consistently and repeat.

Reveal: Experimental controls, confounding, replication, measurement reliability and limits on causal inference.

Transfer: Design a fair comparison of two soil mixtures.

## 3. Business — reducing customer drop-off

Opening: A subscription service notices that many new customers stop using it within two weeks. You can only make one major change this month. How would you decide what to change?

Possible learner idea: Interview people who canceled and redesign the onboarding screen.

Meaningful challenge: Only a few former customers agree to interviews. How might their answers mislead you?

Possible revision: Combine interviews with behavior data and compare customer groups.

Reveal: Customer discovery, selection bias, cohort analysis, funnel measurement and experiment design. Interviews remain a valid method; they answer different questions from behavioral data.

Transfer: Investigate why users abandon a free trial.

## 4. Design — finding rooms in a public library

Opening: Visitors frequently get lost in a large library, especially when looking for community events. You have a small signage budget. What would you change?

Possible learner idea: Add colorful directional signs at every intersection.

Meaningful challenge: Some visitors have low vision, limited familiarity with the language or difficulty distinguishing colors. What changes?

Possible revision: Use consistent labels, high-contrast cues, simple landmarks and user testing.

Reveal: Wayfinding, information architecture, inclusive design and accessibility trade-offs.

Transfer: Adapt the approach to a hospital waiting area, focusing on navigation rather than medical advice.

## Facilitation reminder

The learner may discover a solution outside the intended concept. Treat it fairly, compare its strengths and limitations, and do not manufacture failure cases to force a preferred answer.
