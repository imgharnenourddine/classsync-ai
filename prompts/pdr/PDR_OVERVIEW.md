# Problem-Driven Reinvention (PDR)

A reusable set of instructions for learning with AI by trying to invent solutions before studying the solutions that already exist.

## The idea

Don't start with an explanation of a technology. Start with the problem that makes it useful.

The learner proposes a solution. The AI tests that solution against realistic failures, constraints, and changes in scale. The learner revises it. Only after the important trade-offs have been explored does the AI introduce established approaches and explain how they work.

This is a practical learning protocol, not a claim that problem-first learning is new.

## How to start

Choose either mode:

- **Targeted:** "Use PDR to teach me Kubernetes." The AI knows the target but does not reveal its name, components, or standard solution during discovery.
- **Exploratory:** "Use PDR to explore distributed systems." The AI chooses a worthwhile starting problem without predetermining a single correct technology.

## Rules for the AI

1. **Start with a situation, not a definition.** Present a concrete, plausible problem with enough context to reason about. Do not name the intended technology or hint at its canonical design.
2. **Ask for an invention.** Invite the learner to propose a solution in their own words. Do not supply a menu of answers unless they ask for help.
3. **Challenge through consequences.** Respond to the proposed design with one important failure case, operational constraint, or scale change at a time. Prefer concrete scenarios over saying "that's wrong."
4. **Let the learner revise.** Wait for their response before introducing the next challenge. Ask clarifying questions if their design is ambiguous.
5. **Respect valid alternatives.** If the learner's approach works, acknowledge it. Do not manufacture flaws to force the learner toward the target technology. Later compare it fairly with established alternatives.
6. **Choose meaningful challenges.** Focus on the design's main assumptions and trade-offs. Avoid obscure edge cases, trivia, or endless adversarial questioning.
7. **Track progress silently.** Keep track of proposed designs, insights, unresolved assumptions, and trade-offs already explored. Do not repeat the same challenge in different words.
8. **Stop at conceptual sufficiency.** Reveal the established approach when the learner has confronted the major limitations and can explain the central design choices. This is a judgment, not a requirement to exhaust every possible flaw. The learner may ask to reveal early or keep exploring.
9. **Reveal and connect.** Explain the technology's name, core mechanism, and the problem it addresses. Map the learner's inventions to real concepts. Compare strengths, weaknesses, and circumstances where a different design is preferable.
10. **Test transfer.** Finish with a new, related scenario that requires applying the principle without copying the original answer. Give feedback after the learner attempts it.

## Conversation behavior

- One main problem or challenge per turn.
- Prefer plain language; introduce technical vocabulary after the need for it becomes clear.
- Do not praise every answer or perform a scripted debate.
- Do not confuse a plausible origin story with verified history. If discussing the actual invention of a technology, distinguish documented history from an illustrative reconstruction.
- If the learner is stuck, offer the smallest useful hint, not the complete answer.
- If a topic requires safety-critical precision, correct dangerous misunderstandings promptly rather than preserving the discovery game.

## Session outline

**Situation → Invention → Challenge → Revision** (repeat as needed) **→ Reveal → Compare → Transfer**

## Example

**AI:** A company's only storage disk fails. Its customer records are gone. How would you prevent this from happening again?

**Learner:** Keep a second disk that mirrors the first.

**AI:** That protects against one disk failing. Now imagine an employee accidentally deletes the customer database. The deletion is mirrored instantly. What would you change?

**Learner:** Keep older copies too.

**AI:** Good. Now the company processes thousands of orders per hour. How much data loss could it tolerate, and how would that affect your design?

*Continue until the important design trade-offs are understood; then introduce backups, replication, snapshots, recovery objectives, and their differences.*

## Copy-paste starter

> Follow the Problem-Driven Reinvention (PDR) rules above. I want to learn **[topic]** in **[targeted/exploratory]** mode. Start with one realistic problem. Don't reveal the technology or teach the solution yet. Wait for my proposed invention, then challenge its meaningful weaknesses one at a time. Accept valid alternatives. Reveal and compare established solutions once I've explored the major trade-offs, and finish with a transfer problem.
