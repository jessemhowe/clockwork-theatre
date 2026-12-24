// Pure reference logic. Feed it server time in seconds and validated actions.
// The host handles distances, obstacles, audio, animation and damage.
export const cues = Object.freeze({
  crouch: 'Curtsy', step: 'Step', jump: 'Leap', spin: 'Turn'
});

export class Duet {
  constructor({ length = 3, seconds = 3, misses = 3 } = {}) {
    if (!Number.isInteger(length) || length < 3 || length > 5 ||
        !Number.isFinite(seconds) || seconds <= 0 ||
        !Number.isInteger(misses) || misses < 1) throw new RangeError('Invalid tuning');
    this.rules = { length, seconds, misses };
    this.state = 'dormant';
    this.partner = null;
    this.moves = [];
    this.index = this.strikes = 0;
    this.deadline = Infinity;
    this.time = 0;
  }

  // Each event returns a single update, or null if ignored.
  enter(state, clip, sound, delay = Infinity) {
    this.state = state;
    this.deadline = this.time + delay;
    return { state, clip, sound, partner: this.partner, strikes: this.strikes,
      expected: state === 'repeat' ? this.moves[this.index] : null,
      deadline: Number.isFinite(this.deadline) ? this.deadline : null };
  }

  prompt(sound = null) {
    return this.enter('repeat', cues[this.moves[this.index]], sound, this.rules.seconds);
  }

  enrage() {
    return this.enter('tantrum', 'Stomp', 'stomp', 1.7);
  }

  miss() {
    this.strikes++;
    if (this.strikes >= this.rules.misses) return this.enrage();
    return this.enter('correct', 'Again', 'again', 1.75);
  }

  send(action, actor, now) {
    if (!Number.isFinite(now) || now < this.time) throw new RangeError('Use monotonic seconds');
    this.time = now;
    const valid = typeof actor === 'string' && actor.length > 0;
    const active = !['dormant', 'safe', 'remorse', 'escaped'].includes(this.state);
    if (action === 'attack' && valid && !['safe','escaped','remorse','chase','tantrum','break'].includes(this.state)) {
      this.partner = actor;
      return this.enrage();
    }
    if (action === 'disconnect' && active && actor === this.partner)
      return this.enter('escaped', 'Dormant', null);
    if (now >= this.deadline) {
      switch (this.state) {
        case 'wake': return this.enter('invite', 'Invite', 'invitation', 4);
        case 'invite': return this.enter('learn', 'OfferHand', null, 8);
        case 'learn': return this.enrage();
        case 'lead': case 'correct': return this.prompt();
        case 'repeat': return this.miss();
        case 'tantrum': return this.enter('break', 'Break', 'please-dont-leave', 5.2);
        case 'break': return this.enter('chase', 'Chase', 'giggle');
      }
    }
    if (action === 'tick' || !valid) return null;
    if (action === 'approach' && this.state === 'dormant') {
      this.partner = actor;
      return this.enter('wake', 'Wake', 'wind', 3.18);
    }
    if (action === 'cutIn' && this.state === 'repeat' && actor !== this.partner) {
      this.partner = actor;
      return this.enter('repeat', cues[this.moves[this.index]], null, this.deadline - now);
    }
    if (actor !== this.partner || !active) return null;
    if (action === 'flee' && ['invite','learn','lead','correct','repeat'].includes(this.state))
      return this.enrage();
    if (this.state === 'chase') {
      if (action === 'caught') return this.enter('remorse', 'Remorse', 'did-i-break-you');
      if (action === 'lost') return this.enter('escaped', 'Dormant', null);
    }
    if (!Object.hasOwn(cues, action)) return null;
    if (this.state === 'learn') {
      this.moves.push(action);
      if (this.moves.length === this.rules.length)
        return { ...this.enter('lead', 'YourTurn', 'your-turn', 2.23), mirror: cues[action] };
      return this.enter('learn', cues[action], 'wind', 8);
    }
    if (this.state === 'repeat') {
      if (action !== this.moves[this.index]) return this.miss();
      if (++this.index === this.moves.length) return this.enter('safe', 'Bow', 'click');
      return this.prompt();
    }
    return null;
  }
}
