import { expect, test } from 'vitest';
import { getPossibleParents, sortFolders, type Folder } from '@/composables/testCases';

const folder = (id: string, parent_folder: string | null = null): Folder => ({
    id,
    parent_folder,
    folder_name: id.toUpperCase(),
    product: 'p',
});
// Sorted by name, the way the api does it
const rows = sortFolders([folder('a', 'c'), folder('b'), folder('c'), folder('d', 'a'), folder('e')]);

test('folders are in the order of the tree', () => {
    expect(rows.map(({ path, depth }) => [path, depth])).toEqual([
        ['B', 0],
        ['C', 0],
        ['C / A', 1],
        ['C / A / D', 2],
        ['E', 0],
    ]);
});

test('a folder can not be moved into itself or what is inside it', () => {
    const parentsOf = (id: string) => getPossibleParents(rows, id).map((row) => row.id);
    expect(parentsOf('c')).toEqual(['b', 'e']);
    expect(parentsOf('a')).toEqual(['b', 'c', 'e']);
    expect(parentsOf('e')).toEqual(['b', 'c', 'a', 'd']);
});
