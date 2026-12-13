function operators_parity(in_file, out_file)
% Run the upstream core functions on fixed inputs with a replayed random
% stream and save their outputs (test only; read only on upstream).
% Called by baseline_py/tests/test_operators_matlab.py, which puts on the
% path: upstream Utility functions, DSDE/, Problems/, 2E-VRPLDTW/, the patch
% dir (aimFcn6, extractdata, DSDE.m local functions) and replay/ (first).
S = load(in_file);
out = struct();

% ---------------------------------------------------------- OperatorDE
c = S.op_de; r = cell(size(c));
for i = 1:numel(c)
    k = c{i}; replay_init(k.u);
    Problem = struct('lower', k.lower, 'upper', k.upper);
    off = OperatorDE(Problem, k.p1, k.p2, k.p3, {k.CR, k.F, k.proM, k.disM});
    r{i} = struct('off', off, 'used', replay_used());
end
out.op_de = r;

% ------------------------------------------------- TournamentSelection
c = S.tournament; r = cell(size(c));
for i = 1:numel(c)
    k = c{i}; replay_init(k.u);
    idx = TournamentSelection(k.K, k.N, k.fit);
    r{i} = struct('idx', idx, 'used', replay_used());
end
out.tournament = r;

% -------------------------------------------------------- UniformPoint
c = S.uniform; r = cell(size(c));
for i = 1:numel(c)
    [W, N] = UniformPoint(c{i}.N, c{i}.M);
    r{i} = struct('W', W, 'N', N);
end
out.uniform = r;

% ---------------------------------------- Neighbor_Sort (DSDE.m local)
c = S.neighbor; r = cell(size(c));
for i = 1:numel(c)
    k = c{i}; replay_init(k.u);
    n = size(k.objs, 1);
    P = SOLUTION((1:n)', k.objs, zeros(n, 5), cell(n, 1));
    [M1, M2] = Neighbor_Sort(P, k.zmin);
    r{i} = struct('i1', M1.decs, 'i2', M2.decs, 'used', replay_used());
end
out.neighbor = r;

% ---------------------------------------------------- NDSort / NDSort_Mod
c = S.ndsort; r = cell(size(c));
for i = 1:numel(c)
    k = c{i};
    if k.constrained
        [F, MaxF] = NDSort(k.objs, k.cons, k.nsort);
    else
        [F, MaxF] = NDSort(k.objs, k.nsort);
    end
    r{i} = struct('front', F, 'maxf', MaxF);
end
out.ndsort = r;

c = S.ndsort_mod; r = cell(size(c));
for i = 1:numel(c)
    k = c{i};
    [F, MaxF] = NDSort_Mod(k.objs, k.cons, k.nsort, k.decs, k.R);
    r{i} = struct('front', F, 'maxf', MaxF);
end
out.ndsort_mod = r;

% ------------------------------------------- EnvironmentalSelection_M
c = S.envsel; r = cell(size(c));
for i = 1:numel(c)
    k = c{i}; replay_init(k.u);
    n = size(k.objs, 1);
    Problem = struct('FE', k.fe, 'maxFE', k.maxfe, 'D', size(k.decs, 2));
    P = SOLUTION(k.decs, k.objs, k.cons, cell(n, 1));
    [Q, F] = EnvironmentalSelection_M(Problem, P, k.N, k.Z, k.zmin, k.R, k.epsilon);
    r{i} = struct('decs', Q.decs, 'cons', Q.cons, 'front', F, 'used', replay_used());
end
out.envsel = r;

% ------------------------------------------------------- ArchiveUpdate
c = S.archive; r = cell(size(c));
for i = 1:numel(c)
    k = c{i}; replay_init(k.u);
    n = size(k.objs, 1);
    P = SOLUTION(k.decs, k.objs, k.cons, cell(n, 1));
    Q = ArchiveUpdate(P, k.N);
    if isempty(Q), d = zeros(0, size(k.decs, 2)); else, d = Q.decs; end
    r{i} = struct('decs', d, 'used', replay_used());
end
out.archive = r;

% -------------------------------- DSDE.m locals: overall_cv, Cal_PND, DE draws
c = S.dsde_locals; r = cell(size(c));
for i = 1:numel(c)
    k = c{i}; replay_init(k.u);
    n = size(k.objs, 1);
    P = SOLUTION(zeros(n, 1), k.objs, k.cons, cell(n, 1));
    de = {rand(), rand(), rand(), rand()};  % DSDE.m:63 argument
    r{i} = struct('cv', overall_cv(k.cons), 'pnd', Cal_PND(P), 'de', cell2mat(de), ...
                  'used', replay_used());
end
out.dsde_locals = r;

% ---------------- Problem Evaluation: window relaxation + elite guidance
c = S.evaluation; r = cell(size(c));
for i = 1:numel(c)
    k = c{i};
    Pro = feval(k.cls, 'N', size(k.dec, 1), 'maxFE', k.maxfe);
    Pro.data.algorithm = 'DSDE';
    Pro.FE = k.fe;
    Pro.data.elite = k.elite;
    replay_init(k.u);
    P = Pro.Evaluation(k.dec);
    r{i} = struct('decs', P.decs, 'objs', P.objs, 'cons', P.cons, 'windows', Pro.data.Windows, ...
                  'elite', Pro.data.elite, 'fe', Pro.FE, 'used', replay_used());
end
out.evaluation = r;

% ------------------------- aimFcn6 incl. local search levels (deterministic)
c = S.decode; r = cell(size(c));
for i = 1:numel(c)
    k = c{i};
    Pro = feval(k.cls, 'N', 20, 'maxFE', 2000);
    data = Pro.data; data.algorithm = 'DSDE';
    n = size(k.X, 1); O = zeros(n, 2); C = zeros(n, 5); seq = cell(n, 1); rt = cell(n, 1);
    for j = 1:n
        [O(j,1), O(j,2), C(j,1), C(j,2), C(j,3), C(j,4), C(j,5), A] = aimFcn6(k.X(j,:), data);
        seq{j} = A{1}; rt{j} = A{2};
    end
    r{i} = struct('O', O, 'C', C, 'seq_sat', {seq}, 'route2', {rt});
end
out.decode = r;

out.which_rand = which('rand');
out.which_aimfcn6 = which('aimFcn6');
out.which_tv = which('time_violate');
save(out_file, '-struct', 'out');
end
