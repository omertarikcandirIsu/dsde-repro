function dump_instances(out_file, names)
% Dump what the upstream extractdata.m (+ the T1/T2 lines of Ca*_TW.m)
% produces for the given instance names (cell array; empty = all 240).
% Expects a path-patched copy of extractdata.m on the MATLAB path; see
% ../matlab_parity.py. Writes a -v7 .mat file with struct array `out`.
out = struct('name', {});
k = 0;
for set = 1:4
    for seq = 1:60
        [vrp2e, tw, ts, demand, type, dis_ds, dis_sc, nd, ns, nc] = extractdata(set, seq);
        if ~isempty(names) && ~any(strcmp(names, vrp2e.case_name))
            continue
        end
        k = k + 1;
        out(k).name = vrp2e.case_name;
        out(k).num = [nd ns nc];
        out(k).coord_dep = vrp2e.coord_dep;
        out(k).coord_sat = vrp2e.coord_sat;
        out(k).coord_cus = vrp2e.coord_cus;
        out(k).demand = demand;
        out(k).is_pickup = double(strcmp(type, 'pickup'));
        out(k).is_delivery = double(strcmp(type, 'delivery'));
        out(k).windows = tw;
        out(k).service = ts';
        out(k).fleet = vrp2e.fleet;
        out(k).dis_ds = dis_ds;
        out(k).dis_sc = dis_sc;
        out(k).T1 = 60 * dis_ds(:, nd+1:end) / 30;  % Ca*_TW.m:45,48 (v = [30,10])
        out(k).T2 = 60 * dis_sc(:, ns+1:end) / 10;  % Ca*_TW.m:46,49
        out(k).E = vrp2e.E;
        out(k).V = vrp2e.V;
    end
end
meta.version = version;
% the shim folder (with its marker pdist2_shim.m) is on the path only when
% the toolbox pdist2 is missing
meta.pdist2_shim = double(exist('pdist2_shim', 'file') > 0);
save(out_file, 'out', 'meta', '-v7');
fprintf('dumped %d instances\n', k);
end
