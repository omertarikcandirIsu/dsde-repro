function eval_route2(in_file, out_file, prob_name, k1)
% Evaluate flat second-echelon vectors (route2) with the upstream evaluation
% chain of aimFcn6.m (lines 289-299): insert_sat -> msecond -> mfirst ->
% time_violate, with the problem file's data (original windows, tau_load = 5).
% Read only on upstream. Input: R (cell of row vectors). Output: O (n x 2),
% C (n x 5), SEQ / CAP (cells: seq_sat, cap_sat).
U = getenv('DSDE_UPSTREAM');
addpath([U '/Problems'], [U '/Algorithms/2E-VRPLDTW']);
addpath([U '/Problems/Multi-objective optimization/2ELD_TW/2E_' strrep(prob_name, '_TW', '')]);
if ~exist('pdist2', 'file') || ~exist('unifrnd', 'file') || ~exist('randsample', 'file')
    addpath(getenv('DSDE_SHIM_DIR'));
end
addpath(getenv('DSDE_PATCH_DIRS'));
S = load(in_file);
P = feval(prob_name, 'N', 20, 'maxFE', 2000);
data = P.data; data.algorithm = 'DSDE';
if nargin > 3 && k1 > 0  % code-path test only: smaller truck capacity forces several trips
    data.vrp2e.fleet(1,1) = k1;
end
vrp2e = data.vrp2e;
n = numel(S.R); O = zeros(n, 2); C = zeros(n, 5); SEQ = cell(n, 1); CAP = cell(n, 1);
for i = 1:n
    r = double(S.R{i}(:)');
    [seq_sat, cap_sat] = insert_sat(vrp2e, r);
    [equip_cost2, energy_cost2, c_weight, c_energy] = msecond(data.vrp2e, r, seq_sat, data);
    [equip_cost1, energy_cost1, fvlt1] = mfirst(vrp2e, seq_sat, cap_sat);
    c4 = time_violate(seq_sat, r, data, vrp2e);
    O(i, :) = [equip_cost1 + equip_cost2, energy_cost1 + energy_cost2];
    C(i, :) = [c_weight, c_energy, fvlt1, c4, c_weight + c_energy + fvlt1 + c4];
    SEQ{i} = seq_sat; CAP{i} = cap_sat;
end
save(out_file, 'O', 'C', 'SEQ', 'CAP');
end
