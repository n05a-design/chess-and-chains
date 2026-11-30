// Compare Chess & Chains NDJSON with a separately installed chess.js 1.4.0.
// SPDX-License-Identifier: MPL-2.0
const assert = require('node:assert/strict');
const { createReadStream } = require('node:fs');
const { resolve } = require('node:path');
const { createInterface } = require('node:readline');

const [modulePath, corpusPath] = process.argv.slice(2);
if (!modulePath || !corpusPath) {
  throw new Error('Usage: node scripts/check_chess_reference.cjs CHESS_JS_DIR CORPUS_NDJSON');
}
const { Chess } = require(resolve(modulePath));

function uci(move) {
  return move.from + move.to + (move.promotion || '');
}

async function main() {
  const input = createInterface({ input: createReadStream(corpusPath), crlfDelay: Infinity });
  let count = 0;
  let notation = 0;
  let undo = 0;
  for await (const row of input) {
    const { label, initial, positions } = JSON.parse(row);
    const chess = new Chess(initial);
    const prefix = [];
    for (const position of positions) {
      try {
        const legal = chess.moves({ verbose: true });
        assert.deepEqual(legal.map(uci).sort(), position.moves, 'legal move set');
        assert.equal(chess.fen(), position.fen, 'FEN with legally usable en passant');
        assert.equal(chess.isCheck(), position.check, 'check');
        assert.equal(chess.isCheckmate(), position.check && !position.moves.length, 'mate');
        assert.equal(chess.isStalemate(), !position.check && !position.moves.length, 'stalemate');
        for (const [move, san] of Object.entries(position.san)) {
          assert.equal(legal.find(candidate => uci(candidate) === move)?.san, san, 'SAN');
          notation++;
        }
        if (position.played !== null) {
          const move = legal.find(candidate => uci(candidate) === position.played);
          chess.move(move.san, { strict: true });
          assert.equal(uci(chess.undo()), position.played, 'make/unmake move');
          assert.equal(chess.fen(), position.fen, 'position after undo');
          chess.move(move.san, { strict: true });
          prefix.push(position.played);
          undo++;
        }
      } catch (error) {
        console.error(JSON.stringify({ label, ply: prefix.length, initial, prefix, position }));
        throw error;
      }
      count++;
    }
  }
  assert.ok(count, 'empty corpus');
  console.log(JSON.stringify({ positions: count, san_comparisons: notation, undo_roundtrips: undo }));
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
