function dump_saved_with_routes(data_dir, problems_dir, pattern, out_file)
% Export saved PlatEMO results (Data/DSDE, save = 1) with the stored routes
% (SOLUTION.add{1,1} = {seq_sat; route2; end_sat}). Read only.
addpath(problems_dir);
files = dir(fullfile(data_dir, pattern));
files = files(~startsWith({files.name}, '._'));
n = numel(files);
name = cell(n,1); fe = zeros(n,1); hv = nan(n,1); runtime = nan(n,1);
objs = cell(n,1); cons = cell(n,1); decs = cell(n,1); seq_sat = cell(n,1); route2 = cell(n,1);
for i = 1:n
    S = load(fullfile(data_dir, files(i).name));
    name{i} = files(i).name; fe(i) = S.result{end,1}; P = S.result{end,2};
    objs{i} = P.objs; cons{i} = P.cons; decs{i} = P.decs;
    ss = cell(numel(P),1); rr = cell(numel(P),1);
    for j = 1:numel(P)
        a = P(j).add;
        if iscell(a) && ~isempty(a) && iscell(a{1,1}), a = a{1,1}; end
        if iscell(a) && numel(a) >= 2, ss{j} = double(a{1}); rr{j} = double(a{2}); end
    end
    seq_sat{i} = ss; route2{i} = rr;
    if isfield(S.metric, 'HV'), hv(i) = S.metric.HV; end
    if isfield(S.metric, 'runtime'), runtime(i) = S.metric.runtime; end
end
save(out_file, 'name', 'fe', 'hv', 'runtime', 'objs', 'cons', 'decs', 'seq_sat', 'route2', '-v7');
fprintf('exported %d files\n', n);
end
