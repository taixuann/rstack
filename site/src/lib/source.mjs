// Where a generated page comes from: its source path, the commit that last changed it and the link to that file.
import copy from '../../config/copy.json';

export const source = ({ source: path, commit }) => path && { path, commit: commit && commit !== 'uncommitted' ? commit : undefined, url: `${copy.site.repo}/blob/${commit && commit !== 'uncommitted' ? commit : 'main'}/${path}` };
