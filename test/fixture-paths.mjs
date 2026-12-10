// SPDX-FileCopyrightText: 2026 Will Rudolph
// SPDX-License-Identifier: Apache-2.0
// Location of the repository's current fixture set, shared by the node tests.
import path from 'node:path';
import {fileURLToPath} from 'node:url';

export const repo = path.resolve(fileURLToPath(new URL('../', import.meta.url)));
export const currentManifest = path.join(repo, 'conformance/fixtures/rtj/v1/manifest.json');
