function eval_aimfcn6(in_file, out_file, prob_name)
% Evaluate decision vectors X (rows) with the upstream aimFcn6 and the data
% of the upstream problem file (original windows). Read only on upstream.
U = getenv('DSDE_UPSTREAM');
addpath([U '/Problems'], [U '/Algorithms/2E-VRPLDTW']);
addpath([U '/Problems/Multi-objective optimization/2ELD_TW/2E_' strrep(prob_name, '_TW', '')]);
if ~exist('pdist2', 'file') || ~exist('unifrnd', 'file') || ~exist('randsample', 'file')
    addpath(getenv('DSDE_SHIM_DIR'));  % Statistics Toolbox missing: stand-ins
end
addpath(getenv('DSDE_PATCH_DIRS'));
S = load(in_file);
P = feval(prob_name, 'N', 20, 'maxFE', 2000);
data = P.data; data.algorithm = 'DSDE';
n = size(S.X, 1); O = zeros(n, 2); C = zeros(n, 5);
for i = 1:n
    [O(i,1), O(i,2), C(i,1), C(i,2), C(i,3), C(i,4), C(i,5), ~] = aimFcn6(S.X(i,:), data);
end
which_aim = which('aimFcn6');
which_tv = which('time_violate');
save(out_file, 'O', 'C', 'which_aim', 'which_tv');
end
