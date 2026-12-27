const STORAGE_KEY = 'fleetDashboardPersistentRows_v3';
const CTRL_BRANCH_ALIASES = [
  'controlling staff name','controling staff name',
  'controlling staff','controling staff',
  'controlling person name','controlling person',
  'controlling name','controlling branch','controlling'
];

function findCtrlBranchKey(keys){
  for(const a of CTRL_BRANCH_ALIASES){
    const exact = keys.find(k => norm(k) === a);
    if(exact !== undefined) return exact;
  }
  for(const a of CTRL_BRANCH_ALIASES){
    if(a === 'controlling') continue;
    const partial = keys.find(k => norm(k).includes(a));
    if(partial !== undefined) return partial;
  }
  return null;
}
