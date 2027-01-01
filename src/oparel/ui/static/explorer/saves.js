// Saves run one after the other, and none of them overwrites what someone else changed meanwhile.

/**
 * An answer is given to what was in view. Someone else's change only arrives with a reload, so every
 * reload goes through `replace`: it notes which waiting answers were given to something that is no
 * longer there. The own saves in between change the loaded data in place and are no conflict.
 */
export class Saves {
  /** `reload` loads the current state and ends in `replace`; `onBusy` hears when work starts and ends. */
  constructor(reload, onBusy) {
    Object.assign(this, {reload, onBusy});
    this.waiting = new Set();
    this.last = null;
  }

  get busy() { return this.last !== null; }

  /** `also` are answers that are still being typed. They get the same `changed` mark. */
  replace(change, also = []) {
    const before = [...this.waiting, ...also].map(answer => [answer, answer.seen()]);
    change();
    for (const [answer, seen] of before) if (answer.seen() !== seen) answer.changed = true;
  }

  /** Resolves to `null` once `run` has saved, or to the error that kept it from saving. */
  add(seen, run) {
    const answer = {seen, run, changed: false};
    this.waiting.add(answer);
    const saved = Promise.resolve(this.last).then(() => this.save(answer));
    const last = saved.then(() => {
      this.waiting.delete(answer);
      if (this.last !== last) return;
      this.last = null;
      this.onBusy(false);
    });
    this.last = last;
    this.onBusy(true);
    return saved;
  }

  /** A change elsewhere in the same database only costs a second try. */
  async save(answer) {
    for (let again = false; ; again = true) {
      if (answer.changed) return Object.assign(new Error("Someone else changed this."), {code: "stale_graph"});
      const failed = await answer.run().then(() => null, error => error);
      if (failed?.code !== "stale_graph" || again) return failed;
      if (!await this.reload().then(() => true, () => false)) return failed;
    }
  }
}
