function div_decode(in_file, out_file)
% Decodes the two diverging offspring with the unchanged aimFcn6 (tau_load 0 copy on the patch path).
U = getenv('DSDE_UPSTREAM'); addpath(genpath([U '/Algorithms'])); addpath([U '/Problems'], [U '/Metrics']);
addpath([U '/Problems/Multi-objective optimization/2ELD_TW/2E_Ca1_23_100']);
if ~exist('pdist2','file') || ~exist('unifrnd','file') || ~exist('randsample','file'), addpath(getenv('DSDE_SHIM_DIR')); end
addpath(getenv('DSDE_PATCH_DIRS'));
S = load(in_file); Pro = Ca1_23_100_TW('N', 20, 'maxFE', 2000); D = Pro.data; D.algorithm = 'DSDE';
o = struct();
for k = 1:2
    D.Windows = S.(sprintf('W%d', k));
    [a,b,c1,c2,c3,c4,c5,r] = aimFcn6(S.(sprintf('dec%d', k)), D);
    o.(sprintf('objs%d', k)) = [a b]; o.(sprintf('cons%d', k)) = [c1 c2 c3 c4 c5];
    o.(sprintf('route%d', k)) = double(r{2}); o.(sprintf('seq%d', k)) = double(r{1});
end
o.which_tv = which('time_violate'); save(out_file, '-struct', 'o');
end
