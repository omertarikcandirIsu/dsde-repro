function run_dsde_gen_parity(prob_name, maxFE, mode, seed_or_file, replay_dir, out_file)
% One DSDE run for the generation-level RNG parity (test only; read only on
% upstream). mode 'replay': the U(0,1) stream in seed_or_file (variable u)
% drives rand/randi/randperm/randsample (stand-ins in replay_dir, first on the
% path); mode 'builtin': rng(seed_or_file). DSDE.m is the instrumented copy if
% the patch dir holds one (GENLOG then has the per-generation records).
global GENLOG
GENLOG = {};
U = getenv('DSDE_UPSTREAM');
addpath(genpath([U '/Algorithms']));
addpath([U '/Problems'], [U '/Metrics']);
addpath([U '/Problems/Multi-objective optimization/2ELD_TW/2E_' strrep(prob_name, '_TW', '')]);
if ~exist('pdist2', 'file') || ~exist('unifrnd', 'file') || ~exist('randsample', 'file')
    addpath(getenv('DSDE_SHIM_DIR'));  % Statistics Toolbox missing: stand-ins
end
addpath(getenv('DSDE_PATCH_DIRS'));    % patched copies shadow the originals
if strcmp(mode, 'replay')
    addpath(replay_dir);               % last addpath = first on the path
    S = load(seed_or_file);
    replay_init(S.u);
else
    rng(seed_or_file);
end
Alg = DSDE('save', 1, 'outputFcn', @(a, p) []);
Pro = feval(prob_name, 'N', 20, 'maxFE', maxFE);
Alg.Solve(Pro);
P = Alg.result{end, 2};
objs = P.objs; cons = P.cons; decs = P.decs; fe = Alg.result{end, 1};
if strcmp(mode, 'replay'), used = replay_used(); else, used = -1; end
which_dsde = which('DSDE'); which_rand = which('rand'); which_aim = which('aimFcn6');
which_unifrnd = which('unifrnd'); which_tv = which('time_violate');
genlog = GENLOG;
save(out_file, 'objs', 'cons', 'decs', 'fe', 'used', 'which_dsde', 'which_rand', 'which_aim', ...
     'which_unifrnd', 'which_tv', 'genlog', '-v7');
fprintf('%s maxFE %d (%s): FE %d, replay used %d, %d log records\n', prob_name, maxFE, mode, fe, used, numel(genlog));
end
