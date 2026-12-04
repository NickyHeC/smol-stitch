# When something goes wrong

Find the symptom, try the fixes in order. Most problems are threading,
the needle, or hooping. "Page" means Brother's SE700 Operation Manual.

## Before the machine sews

| Symptom | Fix |
|---|---|
| `smol-stitch find` finds nothing | Touch the machine's screen to wake it. Check its Wi-Fi key shows connected. Mac and machine on the same network (a "guest" network often blocks this). macOS: System Settings > Privacy & Security > Local Network, turn on Terminal. Still nothing: find the machine's address in its Wi-Fi settings and run `smol-stitch send FILE.pes --to 192.168.x.x`. Or use USB. |
| `send` worked but the design isn't on the machine | Look under the **pocket** key, then the **Wi-Fi pocket** (not the machine's memory). It empties when the machine turns off or sleeps: send it again. |
| The USB stick doesn't show the design | The file must be `.pes` (`.phc`, `.dst`, `.pen` also work). Reformat the stick as **MS-DOS (FAT)** in Disk Utility (erases it) and copy again. Some sticks just don't work with the machine: try another. |
| "Pattern extends outside the embroidery frame" | The design is bigger than 100 x 100 mm. Run `smol-stitch check FILE.pes`; remake it smaller with `--width`. |
| `send` says the machine didn't answer, but it's on | A machine that just woke can drop the first requests; `send` keeps asking for about 15 seconds. Touch its screen and send again. |
| **The inner ring pops out** when you smooth the fabric | Don't pull the fabric to make it tight: the screw does that. Take the ring out, tighten the screw a little, hoop again. |
| The design is off-center on the garment | Use the arrow keys on the pattern editing screen, then the position check key, before you start. Next time line the embroidery sheet up with your chalk cross. |

## While it sews

| Symptom | Fix |
|---|---|
| **Top thread breaks** | Re-thread completely with the presser foot **up** (page 23): wrong threading is the cause nine times out of ten. Check the spool cap size and that the thread is behind the needle bar thread guide. Put in a new 75/11 needle. Loosen tension one step. Old or cheap thread breaks: try a new spool. |
| **Bird's nest** (a tangle of thread under the fabric) | Stop. Raise the foot, cut the threads, take the hoop off and carefully cut the tangle from the back. Cause: the top thread was threaded with the presser foot down, so it missed the tension discs. Re-thread with the foot up. Then restart a few stitches back (below). |
| **Bobbin runs out** | The machine stops. Press the thread cutter button, take the hoop off, put in a full bobbin, hoop back on, back up a few stitches (below), continue. |
| **Needle breaks** | Turn off the machine. Remove the pieces (check the bobbin area). New 75/11 needle. Was the fabric thicker than 2 mm, or did the hoop hit something? Is the embroidery foot screw tight? |
| **Loud knocking** | Stop. Embroidery foot loose, needle bent, or the hoop not clicked in. Fix and restart. |
| The design shifted partway | Something bumped the arm or hoop, or the garment's weight dragged it. Support the garment on the table; clear around the machine. |

### Restarting after a break (page 71)

Touch the needle/stitch key, then the back-arrow keys (-1, -10, -100
stitches) to move a few stitches **before** where it broke, then touch
the close key, lower the foot and press Start/Stop. To redo a whole color
from its start, use the color key. If the machine was turned off, it asks
when you turn it back on whether to continue where you left off.

## After it sews

| Symptom | Fix |
|---|---|
| **White bobbin thread shows on top** | Top tension too tight: turn the dial **down** one step (page 72). Or the bobbin was threaded wrong: re-insert it. |
| **Loops of top thread on top** | Top tension too loose: turn the dial **up** one. Or re-thread with the foot up. |
| **Puckering** (fabric wrinkled around the design) | The fabric was stretched in the hoop, or the stabilizer is too light. Knits: cut-away, never tear-away; don't pull the fabric when hooping. A design with lots of fill on a thin tee: make it smaller or use two layers of stabilizer. |
| **Gaps between the fill and the outline** | The fabric moved: hoop tighter (drum tight but not stretched), use a firmer stabilizer, or spray adhesive. |
| **Stitches sink into fuzzy fabric** | Use a water-soluble topper on top (fleece, towels, velvet). A smooth T-shirt doesn't need one. |
| **Small text is unreadable** | Too small for thread: letters at least 6 mm tall. Remake bigger or drop the text. |
| **Holes or a stiff patch** | Too dense for the fabric. Remake with `--for` set to the real fabric (knit vs standard). |

## Getting help

- `smol-stitch check FILE.pes` shows exactly what's in any file and draws
  it.
- Open this repo in Claude Code and describe what you see (a photo of the
  front and back helps): the `embroidery-coach` skill knows this list.
- Brother's how-to videos for the SE700: https://s.brother/cvjap/
