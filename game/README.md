# First integration

[Download the GLB](models/rosalie.glb) · [Game audio](audio) · [Design](../characters/ballerina.md) · [Reference film](../video/the-duet.mp4)

## Model

Import the entire glTF scene with animations on. Units are metres, +Y up, +Z forward. Place the `Rosalie` parent at floor level. Test the clip named `Invite` under a soft key light. If the doll is white, enable the material's vertex color input (`COLOR_0`, linear RGB). Materials are glaze, brass and textile. The film uses additional shader detail.

The doll has 18 rigid mesh nodes with authored transform tracks. Keep their names and transforms. The GLB has no humanoid skeleton. In Blender the imported actions can appear separately for each part, grouped by clip name in NLA tracks. Play the matching tracks together. The model is a detailed prototype with about 155k triangles. Profile before spawning several copies.

Movement across the room is removed from the clips. Drive the parent with your own navigation, turn the parent toward the current partner, and blend between poses. The camera, corridor and player hands are only in the film. Supply collision, line of sight, player input, hit checks and network authority in the host game.

## Clips and audio

| Beat | GLB clip | WAV cue or game action |
| --- | --- | --- |
| Unaware | Dormant | Keep the key still |
| Notice | Wake | wind |
| Ask | Invite | invitation, including the little giggle |
| Offer | OfferHand | Start the [music box](../film/audio/box.wav) quietly |
| Copy | Step, Bow, Leap, Turn | Move the root for a sidestep. Leap is a short movement excerpt. |
| Change leader | YourTurn | Two clicks, then your-turn |
| Demonstrate | Curtsy, Step, Leap, Turn | Play one gesture at a time |
| Correct | Again | again |
| Lose temper | Stomp | Trigger stomp three times, near 0.5, 1.0 and 1.4 seconds |
| Twist | Break | seize and please-dont-leave. Cut the music. |
| Pursue | Chase | giggle. Use your own locomotion speed. |
| Check the fallen partner | Remorse | Start did-i-break-you roughly five seconds into the clip |

The [eleven short cues](audio) are 48 kHz PCM WAVs. The approved invitation is supplied unchanged. The others are separate edits for spatial playback. The [film stems](../film/audio) include the whole music box, unprocessed dialogue and mechanical effects. The GLB carries no sound.

The clips are one-shot excerpts from the film. Blend back to an idle pose after each one. In particular, the chase needs a locomotion loop for sustained pursuit. Use the game character's handling of a lost target to end the chase. Disable capture during the tantrum.

## Controller

[duet.mjs](duet.mjs) is a dependency-free reference for a single encounter. Run the tests with Node 20 or newer from the repository root.

```sh
node --test game/duet.test.mjs
```

```js
import { Duet } from './game/duet.mjs';

const doll = new Duet({ length: 3, seconds: 3, misses: 3 });
doll.send('approach', 'p1', 0);      // Wake
doll.send('tick', null, 3.2);        // Invite
doll.send('tick', null, 7.3);        // OfferHand
doll.send('step', 'p1', 8);
doll.send('crouch', 'p1', 10);
doll.send('jump', 'p1', 12);         // last mirror, then YourTurn
doll.send('tick', null, 14.3);       // expects step
doll.send('step', 'p1', 15);
doll.send('crouch', 'p1', 16);
console.log(doll.send('jump', 'p1', 17).state); // safe
```

- Use a monotonic clock in seconds. Send `tick` every game update before input. Expiry takes priority at the exact deadline. A null result means no change. A returned update identifies the state, animation clip, sound stem, partner, mistake count, expected input and deadline.
- Use a stable, nonempty string as the actor ID. Choose one nearby visible player for `approach`. Send discrete gesture events (`step`, `crouch`, `jump`, optional `spin`). Debounce held input. The controller accepts only the partner's movements.
- Queue the final `mirror` and `YourTurn` on the lead transition. Start the two claps on that transition and play the words after them. The reference clock is intentionally short. If you need to finish the full last gesture first, extend the lead timer by that gesture's duration.
- During a prompt, send `cutIn` only after a nearby teammate bows between Rosalie and her partner. The new partner inherits the current deadline and mistakes. Keep the same prompt playing.
- The first two misses trigger correction. Move closer on the second. The third leads to a tantrum. The host decides when to send `flee`, `attack`, `lost`, `caught` or `disconnect`. Only apply a capture on a validated chase hit. Use a fresh controller for a new encounter.
- The eight-second learning timeout, reaction windows and mistake count are prototype values. The film is a performance reference, not a frame-accurate input test.

## First playtest

1. Approach, wait for the giggle, then teach a sequence. Confirm the key and the visual gesture make sense with audio muted.
2. Finish the sequence, verify the bow and walk back past her safely.
3. Miss once. Cut in with a second player. Verify no time or mistakes are reset.
4. Miss twice more. Put a corner between the player and the charge, then test a clean capture separately.
5. Leave during the invitation and disconnect mid-routine. Confirm she cannot trap a remaining player in a stale encounter.
