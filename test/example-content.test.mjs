// SPDX-FileCopyrightText: 2026 Will Rudolph
// SPDX-License-Identifier: Apache-2.0
// Data-only checks of the fixture examples' sample content; no implementation is imported.
// Ported from conformance-rtj suites/examples/test/sample-data.test.mjs (vitest) to node:test.
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {readFixtures} from '../conformance/suite/fixtures.mjs';
import {currentManifest} from './fixture-paths.mjs';

const fixtures = readFixtures(currentManifest, createHash('sha256').update(readFileSync(currentManifest)).digest('hex'));
const read = name => {
  const entry = fixtures.examples.find(example => example.id === name);
  assert.ok(entry, 'Example not listed in the fixture manifest: ' + name);
  return JSON.parse(readFileSync(entry.absolute, 'utf8'));
};
const nodes = roots => roots.flatMap(n => [n, ...nodes(n.branches ?? [])]);

test('all examples use named domain values instead of generated sample fields', () => {
  for (const example of fixtures.examples) {
    const data = JSON.parse(readFileSync(example.absolute, 'utf8')).data;
    assert.doesNotMatch(JSON.stringify(data), /"sample_\d+"|\b(?:Amber|Birch|Cobalt|Delta|Ember|Fable|Grove|Harbor) [A-Za-z_]+ \d+\b|"pending"/, example.path);
  }
});

for (const [file, targetTypes, edgeType, identity, references] of [
  ['waterUtilitySystem', [2], 3, n => n.id, e => [e.sourceId, e.destinationId]],
  ['railwayNetwork', [2], 3, n => n.id, e => [e.from, e.to]],
  ['gameSceneGraph', [2, 7], 9, n => n.id, e => [e.from, e.to]],
  ['electricalCircuit', [2, 3], 5, n => n.id, e => [e.from.componentId, e.to.componentId]],
  ['miningOperation', [2], 3, n => n.id, e => [e.areaId]],
  ['softwareDependencyGraph', [2], 3, n => n.stave, e => [e.from, e.to]]
]) {
  test(`${file} references resolve within their owning root`, () => {
    for (const root of read(file).data) {
      const all = nodes([root]), targets = all.filter(n => targetTypes.includes(n.rune)).map(identity);
      assert.equal(new Set(targets).size, targets.length);
      const edges = all.filter(n => n.rune === edgeType);
      assert.ok(edges.length > 0);
      for (const edge of edges) for (const ref of references(edge)) assert.ok(targets.includes(ref), `${root.stave}: ${ref}`);
    }
  });
}

test('order payments reconcile with line items and allocation targets total 100 percent', () => {
  for (const root of read('ecommerceOrder').data) {
    const all = nodes([root]);
    const total = all.filter(n => n.rune === 2).reduce((sum, n) => sum + n.quantity * n.unitPrice, 0);
    assert.equal(all.filter(n => n.rune === 3).reduce((sum, n) => sum + n.total, 0), total);
  }
  for (const root of read('investmentPortfolio').data)
    assert.equal(nodes([root]).filter(n => n.rune === 4).reduce((sum, n) => sum + n.percent, 0), 100);
});

test('seats have distinct numbers within table capacity and grades stay within maximum scores', () => {
  for (const table of nodes(read('eventSeatingPlan').data).filter(n => n.rune === 2)) {
    const seats = table.branches ?? [];
    assert.equal(new Set(seats.map(n => n.number)).size, seats.length);
    assert.ok(seats.length <= table.capacity);
    for (const seat of seats) assert.ok(seat.number > 0 && seat.number <= table.capacity);
  }
  for (const grade of nodes(read('schoolCourse').data).filter(n => n.rune === 3))
    assert.ok(grade.score >= 0 && grade.score <= grade.maximumScore);
});

test('sample dates and bounded physical measurements are coherent', () => {
  for (const stay of nodes(read('hotelReservation').data).filter(n => n.rune === 2))
    assert.ok(Date.parse(stay.checkOut) > Date.parse(stay.checkIn));
  for (const cert of read('digitalCertificate').data)
    assert.ok(Date.parse(cert.validity.notAfter) > Date.parse(cert.validity.notBefore));
  for (const n of nodes(read('weatherStation').data).filter(n => n.rune === 2)) {
    assert.ok(n.humidityPercent >= 0 && n.humidityPercent <= 100);
    assert.ok(Number.isFinite(Date.parse(n.timestamp)));
  }
  for (const n of nodes(read('waterUtilitySystem').data).filter(n => n.rune === 2))
    assert.ok(n.levelPercent >= 0 && n.levelPercent <= 100);
});

test('recipe examples include their main ingredient and consecutive instructions', () => {
  const primary = {vegetable_stew: 'mixed_vegetables', herb_pasta: 'dried_pasta', roasted_squash: 'butternut_squash', tomato_soup: 'ripe_tomatoes'};
  for (const recipe of nodes(read('recipeBook').data).filter(n => n.rune === 2)) {
    const ingredients = recipe.branches.filter(n => n.rune === 3), steps = recipe.branches.filter(n => n.rune === 4);
    assert.ok(ingredients.map(n => n.stave).includes(primary[recipe.stave]));
    assert.deepEqual(steps.map(n => n.order), steps.map((_, i) => i + 1));
    assert.ok(ingredients.every(n => n.amount > 0));
  }
});

test('illustrative book identifiers have valid ISBN-13 check digits', () => {
  for (const book of nodes(read('bookCatalog').data).filter(n => n.rune === 2)) {
    assert.match(book.isbn, /^\d{13}$/);
    assert.equal([...book.isbn].reduce((sum, digit, i) => sum + Number(digit) * (i % 2 ? 3 : 1), 0) % 10, 0);
  }
});
