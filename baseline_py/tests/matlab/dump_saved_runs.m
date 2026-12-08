function dump_saved_runs(data_dir, problems_dir, out_file)
% Export PlatEMO result files (save = 1) of one algorithm folder, e.g.
% PlatEMO-2EVRPLDTW/Data/DSDE, to plain arrays. Read only.
% Each file holds result = {FE, Population} and metric (runtime, HV).
addpath(problems_dir);  % SOLUTION class, needed to load the populations
files = dir(fullfile(data_dir, '*.mat'));
files = files(~startsWith({files.name}, '._'));
n = numel(files);
name = cell(n,1); fe = zeros(n,1); hv = nan(n,1); runtime = nan(n,1);
objs = cell(n,1); cons = cell(n,1);
for i = 1:n
    S = load(fullfile(data_dir, files(i).name));
    name{i} = files(i).name;
    fe(i) = S.result{end,1};
    P = S.result{end,2};
    objs{i} = P.objs;
    cons{i} = P.cons;
    if isfield(S.metric, 'HV'), hv(i) = S.metric.HV; end
    if isfield(S.metric, 'runtime'), runtime(i) = S.metric.runtime; end
end
save(out_file, 'name', 'fe', 'hv', 'runtime', 'objs', 'cons', '-v7');
fprintf('exported %d files\n', n);
end
