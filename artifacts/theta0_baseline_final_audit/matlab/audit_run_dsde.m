function audit_run_dsde(seed, prob_name, out_file)
% Final baseline audit: one unchanged upstream DSDE run (rng(seed), N 20, maxFE 2000)
% on the patch path (tau_load copy of time_violate.m, All_routes2 line, CSV path).
% Saves the final population exactly as PlatEMO returns it (Alg.result{end,2}):
%   A  objs / cons / decs and the stored routes (SOLUTION.add = {seq_sat; route2; end_sat})
%   C  every final dec decoded again by aimFcn6 with the original windows
%      (Pro.data.Windows reset to start_time / end_time; no elite guidance, no DSDE step).
% Read only on the upstream folder; the algorithm is not changed.
U = getenv('DSDE_UPSTREAM');
addpath(genpath([U '/Algorithms']));
addpath([U '/Problems'], [U '/Metrics']);
addpath([U '/Problems/Multi-objective optimization/2ELD_TW/2E_' strrep(prob_name, '_TW', '')]);
if ~exist('pdist2', 'file') || ~exist('unifrnd', 'file') || ~exist('randsample', 'file')
    addpath(getenv('DSDE_SHIM_DIR'));
end
addpath(getenv('DSDE_PATCH_DIRS'));
rng(seed);
Alg = DSDE('save', 1, 'outputFcn', @(a, p) []);
Pro = feval(prob_name, 'N', 20, 'maxFE', 2000);
t = tic; Alg.Solve(Pro); rt = toc(t);
P = Alg.result{end, 2};
objs = P.objs; cons = P.cons; decs = P.decs; fe = Alg.result{end, 1};
hv = HV(P, Pro.optimum);
n = numel(P);
seq_sat = cell(n, 1); route2 = cell(n, 1); end_sat = cell(n, 1);
for i = 1:n
    a = P(i).add; a = a{1, 1};  % SOLUTION.add{1,1} = {seq_sat; route2; end_sat} (DSDE.m Update_time)
    seq_sat{i} = double(a{1}); route2{i} = double(a{2}); end_sat{i} = double(a{3});
end
windows_end_of_run = Pro.data.Windows;
D = Pro.data;
D.Windows(:, 1) = D.start_time; D.Windows(:, 2) = D.end_time;
windows_original = D.Windows;
c_objs = zeros(n, 2); c_cons = zeros(n, 5); c_route2 = cell(n, 1); c_seq_sat = cell(n, 1);
for i = 1:n
    [c_objs(i,1), c_objs(i,2), c_cons(i,1), c_cons(i,2), c_cons(i,3), c_cons(i,4), c_cons(i,5), r] = aimFcn6(decs(i, :), D);
    c_seq_sat{i} = double(r{1}); c_route2{i} = double(r{2});
end
which_aim = which('aimFcn6'); which_tv = which('time_violate'); which_pro = which(prob_name);
save(out_file, 'objs', 'cons', 'decs', 'hv', 'rt', 'fe', 'seq_sat', 'route2', 'end_sat', ...
     'c_objs', 'c_cons', 'c_route2', 'c_seq_sat', 'windows_end_of_run', 'windows_original', ...
     'which_aim', 'which_tv', 'which_pro');
fprintf('%s seed %d: HV %.6f fe %d (%.1fs)\n', prob_name, seed, hv, fe, rt);
end
