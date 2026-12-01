# smol-stitch

A Mac CLI and beginner guides for making merch on a Brother SE700
embroidery machine. Users usually have no embroidery experience.

- Skills in `.claude/skills/`: `embroidery-design` (artwork that sews
  well), `embroidery-file` (make, check, send), `embroidery-coach`
  (live help at the machine).
- Run the CLI as `./smol-stitch <command>` from this folder.
- Machine facts come from Brother's SE700 manual (888-P10) and are cited
  in `docs/`. Don't invent machine steps; read the docs.
- Tests: `python3 -m unittest discover tests`. The end-to-end test needs
  ZigZag (`./smol-stitch setup`).
- Docs style: plain words, short steps, metric with inches, no em or en
  dashes.
