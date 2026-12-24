# Clockwork Theatre

Three wind-up performers for a co-op horror game. The Ballerina is ready for a first prototype. The Marionette and the Jester are visual concepts with room to experiment.

![Rosalie in the maintenance corridor](art/rosalie.jpg)

**[Watch The Duet · 54 seconds](video/the-duet.mp4)** · [Captions](video/the-duet.srt) · [Animated GLB](game/models/rosalie.glb) · [Voice and sound cues](game/audio) · [Implementation guide](game/README.md)

## Start with Rosalie

A porcelain ballerina wakes in a service corridor. She waves, asks *“Will you dance with me?”* and giggles into her hands. At first she copies your movements. Once her key is wound, she expects you to copy hers. Her smile stays painted in place through the entire encounter.

1. Import [Rosalie](game/models/rosalie.glb) as a scene. Keep the animated part hierarchy and vertex colors. Place the root on the floor facing the player.
2. Play `Dormant`, then `Wake`. Start `Invite` and [the approved invitation](game/audio/invitation.wav) together.
3. Wire crouch, sidestep and jump to [the duet controller](game/duet.mjs), or port its transitions to your engine. Test one successful routine and one interrupted routine.
4. Compare the gestures, pacing and sound against [the film](video/the-duet.mp4). The film shows one possible failure path. Its camera and lighting are separate from the character model.

## Character sheets

| Performer | Design | Status |
| --- | --- | --- |
| [Rosalie, the Ballerina](characters/ballerina.md) | Pink silk, heart, brass winding key | Personality and voice selected. Animated model, sound cues and reference logic included. |
| [The Marionette](characters/marionette.md) | Painted stars, suspended wooden limbs, white mask | Original art and movement ideas |
| [The Jester](characters/jester.md) | Diamond stockings, velvet cap, bells and unicycle | Original art and reveal ideas |

[Shared lore and open decisions](characters/theatre.md) · [Film source and asset rebuild](film/README.md)

## Original artwork

![Ballerina on the left, Marionette on the right](art/ballerina-and-marionette.jpg)

![Jester riding a unicycle and lunging at the viewer](art/jester.png)

The two artwork files are the supplied originals. The animated doll is a stylized 3D interpretation. The film uses AI-generated voice, original music-box audio and effects. No third-party game files, fonts, engine or external code libraries are bundled. No open-source or asset redistribution license has been assigned.
