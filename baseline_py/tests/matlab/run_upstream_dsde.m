function run_upstream_dsde(seed, prob_name, out_file)
% One run of the upstream DSDE (PlatEMO) on one problem; read only on the
% upstream folder. Needs the patched aimFcn6.m / extractdata.m (and, without
% the Statistics Toolbox, the shims) first on the path; see
% ../../compare_hv_matlab.py. DSDE.m:49-55 also writes two files named
% 'F:\Onedrive\...\DSDN_<problem>_HV/CV.mat' into the current folder.
U = getenv('DSDE_UPSTREAM');
addpath(genpath([U '/Algorithms']));
addpath([U '/Problems'], [U '/Metrics']);
addpath([U '/Problems/Multi-objective optimization/2ELD_TW/2E_' strrep(prob_name, '_TW', '')]);
if ~exist('pdist2', 'file') || ~exist('unifrnd', 'file') || ~exist('randsample', 'file')
    addpath(getenv('DSDE_SHIM_DIR'));  % Statistics Toolbox missing: stand-ins
end
addpath(getenv('DSDE_PATCH_DIRS'));  % patched files shadow the originals
rng(seed);
Alg = DSDE('save', 1, 'outputFcn', @(a, p) []);
Pro = feval(prob_name, 'N', 20, 'maxFE', 2000);
t = tic; Alg.Solve(Pro); rt = toc(t);
P = Alg.result{end, 2};
objs = P.objs; cons = P.cons; decs = P.decs; hv = HV(P, Pro.optimum); fe = Alg.result{end, 1};
which_aim = which('aimFcn6');
which_pro = which(prob_name);
save(out_file, 'objs', 'cons', 'decs', 'hv', 'rt', 'fe', 'which_aim', 'which_pro');
fprintf('%s seed %d: HV %.6f (%.1fs)\n', prob_name, seed, hv, rt);
end
