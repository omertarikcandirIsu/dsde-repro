function envsel_edge_parity(in_file, out_file)
% Edge cases of EnvironmentalSelection_M.m and its local LastSelection
% (duplicates, singular intercept system, NaN distances, ties). Test only;
% read only on upstream. Called by baseline_py/tests/test_envsel_edge_cases.py,
% which puts on the path: upstream Utility functions, DSDE/, Problems/, the
% patch dir with a verbatim copy of LastSelection, and replay/ (first).
S = load(in_file);
out = struct();

c = S.lastsel; r = cell(size(c));
for i = 1:numel(c)
    k = c{i}; replay_init(k.u);
    lastwarn('');
    Choose = LastSelection(k.obj1, k.obj2, k.K, k.Z, k.zmin);
    [msg, id] = lastwarn();
    r{i} = struct('choose', double(Choose), 'used', replay_used(), 'warn', msg, 'warn_id', id);
end
out.lastsel = r;

c = S.envsel; r = cell(size(c));
for i = 1:numel(c)
    k = c{i}; replay_init(k.u);
    n = size(k.objs, 1);
    Problem = struct('FE', k.fe, 'maxFE', k.maxfe, 'D', size(k.decs, 2));
    P = SOLUTION(k.decs, k.objs, k.cons, cell(n, 1));
    lastwarn('');
    [Q, F] = EnvironmentalSelection_M(Problem, P, k.N, k.Z, k.zmin, k.R, k.epsilon);
    [msg, id] = lastwarn();
    r{i} = struct('decs', Q.decs, 'cons', Q.cons, 'front', F, 'used', replay_used(), ...
                  'warn', msg, 'warn_id', id);
end
out.envsel = r;

out.which_rand = which('rand');
out.which_lastsel = which('LastSelection');
save(out_file, 'out', '-v7');
end
