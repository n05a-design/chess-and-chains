// Compare two independent PGN trees and replay all SAN in chess.js.
// SPDX-License-Identifier: MPL-2.0
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { parseGame } from "@mliebelt/pgn-parser";
import { parse } from "@echecs/pgn";
import { Chess } from "chess.js";

const piece = { pawn: "", knight: "N", bishop: "B", rook: "R", queen: "Q", king: "K" };

function echecsMoves(pairs) {
  return pairs.flatMap(([, white, black]) => [white, black].filter(Boolean)).map((move) => {
    const san = move.castling
      ? (move.long ? "O-O-O" : "O-O")
      : piece[move.piece] + (move.from ?? "") + (move.capture ? "x" : "") + move.to
        + (move.promotion ? "=" + piece[move.promotion] : "");
    return {
      san: san + (move.checkmate ? "#" : move.check ? "+" : ""),
      variations: (move.variants ?? []).map(echecsMoves),
    };
  });
}

function mliebeltMoves(moves) {
  return moves.map((move) => ({
    san: move.notation.notation,
    variations: (move.variations ?? []).map(mliebeltMoves),
  }));
}

function leafPaths(moves, board, prefix = []) {
  if (!moves.length) return [prefix];
  const [node, ...continuation] = moves;
  const move = board.move(node.san, { strict: true });
  const paths = leafPaths(continuation, board, [...prefix, move.lan]);
  board.undo();
  for (const variation of node.variations) {
    paths.push(...leafPaths(variation, board, prefix));
  }
  return paths;
}

const corpus = readFileSync(process.argv[2], "utf8").trim().split(/\r?\n/).map(JSON.parse);
for (const { label, title, fen, lines, pgn } of corpus) {
  const [, movetext] = pgn.split("\n\n");
  assert.ok(movetext.split("\n").every((line) => line.length < 80), label + " line width");
  const a = parseGame(pgn);
  const games = parse(pgn);
  assert.equal(games.length, 1, label);
  const [b] = games;
  for (const [reader, tags, tree] of [
    ["mliebelt", a.tags, mliebeltMoves(a.moves)],
    ["echecs", b.meta, echecsMoves(b.moves)],
  ]) {
    const identity = `${label} / ${reader}`;
    assert.equal(tags.Event, title, identity);
    assert.equal(tags.Result, "*", identity);
    assert.equal(tags.FEN ?? null, fen, identity);
    assert.match(tags.RepertoireNotice, /internal roles and notes/, identity);
    if (fen) assert.equal(String(tags.SetUp), "1", identity);
    assert.deepEqual(leafPaths(tree, new Chess(fen ?? undefined)), lines, identity);
  }
  const main = new Chess();
  if (label === "nested") {
    // chess.js 1.4.0's PGN parser rejects the escaped quotation marks.
    assert.throws(() => main.loadPgn(pgn, { strict: true }), /tag pair/);
  } else {
    main.loadPgn(pgn, { strict: true });
    assert.deepEqual(main.history({ verbose: true }).map((move) => move.lan), lines[0], label + " / chess.js");
  }
  console.log(`${label}: ${lines.filter((line) => line.length).length} branch(es)`);
}
