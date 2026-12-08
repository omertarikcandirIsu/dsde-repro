clear; clc;

%% ===================== 路径设置 =====================

base_dir = 'D:\OneDrive-CSU\OneDrive - csu.edu.cn\Experiment\2EVRPLDTW-LoadingQueue\Data\';
out_dir  = 'D:\OneDrive-CSU\OneDrive - csu.edu.cn\Experiment\2EVRPLDTW-LoadingQueue\Data_handle\';

if ~exist(out_dir, 'dir')
    mkdir(out_dir);
end

%% ===================== 参数设置 =====================

cv_threshold = 0;

% 输出 Pareto Set 中目标值的小数位数
obj_digits = 2;

% Delivery:Pickup ratio 文件夹
ratio_folders = {'37','46','55','64','73'};
ratio_labels  = {'3:7','4:6','5:5','6:4','7:3'};

% theta 对应算法文件夹和文件名前缀
theta_algos = {'DSDE','DSDE1','DSDE2','DSDE3','DSDE4','DSDE5'};
theta_vals  = 0:5;

% 表格中的实例名称
inst_labels = { ...
    'Ca3-3,5,15', ...
    'Ca3-2,3,30', ...
    'Ca4-3,5,50', ...
    'Ca4-3,5,100'};

% 文件名中的实例字段
% 例如：DSDE1_Ca3_23_30_TW_M2_D10_1.mat
inst_sets   = {'Ca3','Ca3','Ca4','Ca4'};
inst_depsat = {'35','23','35','35'};
inst_cus    = {'15','30','50','100'};

num_inst   = length(inst_labels);
num_theta  = length(theta_vals);
num_ratio  = length(ratio_labels);
num_runs   = 8;

%% ===================== 结果容器 =====================

% pareto_str(instance, theta, ratio)：Pareto Set 字符串
pareto_str = cell(num_inst, num_theta, num_ratio);

% pareto_count(instance, theta, ratio)：Pareto Set 数量，仅作为辅助输出
pareto_count = nan(num_inst, num_theta, num_ratio);

% avg_objs(instance, theta, ratio, objective)
avg_objs = nan(num_inst, num_theta, num_ratio, 2);

% 读取统计
read_summary = zeros(num_inst, num_theta, num_ratio);
missing_files = {};

%% ===================== 主循环 =====================

for ii = 1:num_inst
    for tt = 1:num_theta
        algo_name = theta_algos{tt};

        for rr = 1:num_ratio
            ratio_folder = ratio_folders{rr};

            Population = [];

            for run_id = 1:num_runs

                file_name = fullfile(base_dir, ratio_folder, algo_name, ...
                    [algo_name, '_', inst_sets{ii}, '_', inst_depsat{ii}, '_', ...
                    inst_cus{ii}, '_TW_M2_D10_', num2str(run_id), '.mat']);

                if ~isfile(file_name)
                    warning('File not found: %s', file_name);
                    missing_files{end+1,1} = file_name; %#ok<SAGROW>
                    continue;
                end

                data = load(file_name);

                if ~isfield(data, 'result')
                    warning('No variable "result" in file: %s', file_name);
                    continue;
                end

                Pop = data.result{1,2};

                if isempty(Pop)
                    warning('Empty result{1,2}: %s', file_name);
                    continue;
                end

                if isempty(Population)
                    Population = Pop;
                else
                    try
                        Population = [Population, Pop]; %#ok<AGROW>
                    catch
                        try
                            Population = [Population; Pop]; %#ok<AGROW>
                        catch
                            warning('Cannot concatenate population in file: %s', file_name);
                        end
                    end
                end

                read_summary(ii, tt, rr) = read_summary(ii, tt, rr) + 1;
            end

            objs_nd = ExtractFeasibleNondominatedObjs(Population, cv_threshold);

            if isempty(objs_nd)
                pareto_count(ii, tt, rr) = 0;
                pareto_str{ii, tt, rr} = '';
                avg_objs(ii, tt, rr, :) = [NaN, NaN];
                continue;
            end

            % 只保留前两个目标，并去重
            objs_nd = objs_nd(:,1:2);
            objs_nd = unique(objs_nd, 'rows', 'stable');

            pareto_count(ii, tt, rr) = size(objs_nd, 1);
            pareto_str{ii, tt, rr} = FormatParetoSet(objs_nd, obj_digits);

            avg_objs(ii, tt, rr, 1) = mean(objs_nd(:,1), 'omitnan');
            avg_objs(ii, tt, rr, 2) = mean(objs_nd(:,2), 'omitnan');
        end
    end
end

%% ===================== 生成论文表格格式 =====================

% 列：
% Instances | theta | 每个 ratio 两列：Pareto Set, Avg (Obj1,Obj2)
num_rows = 3 + num_inst * num_theta;
num_cols = 2 + num_ratio * 2;

out_cell = cell(num_rows, num_cols);

% 第 1 行
out_cell{1,1} = 'Instances';
out_cell{1,2} = '\theta';

for rr = 1:num_ratio
    col = 3 + (rr-1)*2;
    out_cell{1,col} = ['Delivery:Pickup ', ratio_labels{rr}];
    out_cell{1,col+1} = '';
end

% 第 2 行
out_cell{2,1} = '';
out_cell{2,2} = '';

for rr = 1:num_ratio
    col = 3 + (rr-1)*2;
    out_cell{2,col} = ratio_labels{rr};
    out_cell{2,col+1} = '';
end

% 第 3 行
out_cell{3,1} = '';
out_cell{3,2} = '';

for rr = 1:num_ratio
    col = 3 + (rr-1)*2;
    out_cell{3,col} = 'Pareto Set';
    out_cell{3,col+1} = 'Avg (Obj1,Obj2)';
end

% 数据行
row = 3;

for ii = 1:num_inst
    for tt = 1:num_theta
        row = row + 1;

        if tt == 1
            out_cell{row,1} = inst_labels{ii};
        else
            out_cell{row,1} = '';
        end

        out_cell{row,2} = ['\theta=', num2str(theta_vals(tt))];

        for rr = 1:num_ratio
            col = 3 + (rr-1)*2;

            obj1 = avg_objs(ii, tt, rr, 1);
            obj2 = avg_objs(ii, tt, rr, 2);

            % Pareto Set 列输出所有非支配解的双目标函数值
            out_cell{row,col} = pareto_str{ii, tt, rr};

            % Avg (Obj1,Obj2)
            if isnan(obj1) || isnan(obj2)
                out_cell{row,col+1} = '';
            else
                out_cell{row,col+1} = sprintf(['(%0.',num2str(obj_digits),'f, %0.',num2str(obj_digits),'f)'], obj1, obj2);
            end
        end
    end
end

%% ===================== 输出 Excel =====================

filename_table        = fullfile(out_dir, 'Theta_Ratio_Sensitivity_Table.xlsx');
filename_pareto_count = fullfile(out_dir, 'Theta_Ratio_ParetoSet_Count.xlsx');
filename_avg_obj1     = fullfile(out_dir, 'Theta_Ratio_Avg_Obj1.xlsx');
filename_avg_obj2     = fullfile(out_dir, 'Theta_Ratio_Avg_Obj2.xlsx');
filename_read_summary = fullfile(out_dir, 'Theta_Ratio_ReadSummary.xlsx');
filename_missing      = fullfile(out_dir, 'Theta_Ratio_MissingFiles.xlsx');

writecell(out_cell, filename_table);

count_cell = BuildRawOutputCell(pareto_count, inst_labels, theta_vals, ratio_labels, 'ParetoSetCount');
writecell(count_cell, filename_pareto_count);

obj1_mat = squeeze(avg_objs(:,:,:,1));
obj1_cell = BuildRawOutputCell(obj1_mat, inst_labels, theta_vals, ratio_labels, 'AvgObj1');
writecell(obj1_cell, filename_avg_obj1);

obj2_mat = squeeze(avg_objs(:,:,:,2));
obj2_cell = BuildRawOutputCell(obj2_mat, inst_labels, theta_vals, ratio_labels, 'AvgObj2');
writecell(obj2_cell, filename_avg_obj2);

read_cell = BuildRawOutputCell(read_summary, inst_labels, theta_vals, ratio_labels, 'LoadedRuns');
writecell(read_cell, filename_read_summary);

if ~isempty(missing_files)
    writecell([{'Missing file'}; missing_files], filename_missing);
end

fprintf('\nFinished.\n');
fprintf('Formatted table saved to:\n%s\n', filename_table);
fprintf('Pareto set count saved to:\n%s\n', filename_pareto_count);
fprintf('Avg Obj1 saved to:\n%s\n', filename_avg_obj1);
fprintf('Avg Obj2 saved to:\n%s\n', filename_avg_obj2);
fprintf('Read summary saved to:\n%s\n', filename_read_summary);

if ~isempty(missing_files)
    fprintf('Warning: %d files missing. Missing file list saved to:\n%s\n', ...
        length(missing_files), filename_missing);
end

%% ========================================================================
%% 局部函数：提取 CV < threshold 的非支配解目标值
%% ========================================================================

function objs_nd = ExtractFeasibleNondominatedObjs(Population, cv_threshold)

    objs_nd = [];

    if isempty(Population)
        return;
    end

    objs = GetPopulationObjs(Population);
    cons = GetPopulationCons(Population);

    if isempty(objs)
        return;
    end

    objs = objs(:,1:2);

    % 若没有 cons，则默认全部可行
    if isempty(cons)
        feasible_idx = true(size(objs,1),1);
    else
        % 统一计算约束违反值 CV
        % 如果 cons 为矩阵，则 CV=sum(max(cons,0),2)
        % 如果 cons 为列向量，则 CV=max(cons,0)
        if size(cons,1) ~= size(objs,1)
            warning('The number of constraint rows does not match objective rows. All solutions are treated as feasible.');
            feasible_idx = true(size(objs,1),1);
        else
            CV = sum(max(cons,0), 2);
            feasible_idx = CV <= cv_threshold;
        end
    end

    objs_feas = objs(feasible_idx, :);

    if isempty(objs_feas)
        return;
    end

    % 去除 NaN / Inf
    valid_idx = all(isfinite(objs_feas), 2);
    objs_feas = objs_feas(valid_idx, :);

    if isempty(objs_feas)
        return;
    end

    % 非支配筛选
    nd_idx = NDSortFirstFront(objs_feas);
    objs_nd = objs_feas(nd_idx, :);

    % 去重
    objs_nd = unique(objs_nd, 'rows', 'stable');

    % 按 Obj1 升序排列，便于表格阅读
    objs_nd = sortrows(objs_nd, [1, 2]);
end

%% ========================================================================
%% 局部函数：获取 Population.objs 或 individual.obj
%% ========================================================================

function objs = GetPopulationObjs(Population)

    objs = [];

    if isempty(Population)
        return;
    end

    % PlatEMO SOLUTION 对象通常支持 Population.objs
    try
        objs = Population.objs;
        return;
    catch
    end

    % struct/object array: Population(i).obj
    try
        n = numel(Population);
        temp = [];
        for i = 1:n
            obj_i = Population(i).obj;
            temp = [temp; obj_i(:)']; %#ok<AGROW>
        end
        objs = temp;
        return;
    catch
    end

    % cell array: Population{i}.obj
    try
        n = numel(Population);
        temp = [];
        for i = 1:n
            obj_i = Population{i}.obj;
            temp = [temp; obj_i(:)']; %#ok<AGROW>
        end
        objs = temp;
        return;
    catch
    end
end

%% ========================================================================
%% 局部函数：获取 Population.cons 或 individual.cons
%% ========================================================================

function cons = GetPopulationCons(Population)

    cons = [];

    if isempty(Population)
        return;
    end

    % PlatEMO SOLUTION 对象通常支持 Population.cons
    try
        cons = Population.cons;
        return;
    catch
    end

    % struct/object array: Population(i).cons
    try
        n = numel(Population);
        temp = [];
        for i = 1:n
            con_i = Population(i).cons;
            temp = [temp; con_i(:)']; %#ok<AGROW>
        end
        cons = temp;
        return;
    catch
    end

    % cell array: Population{i}.cons
    try
        n = numel(Population);
        temp = [];
        for i = 1:n
            con_i = Population{i}.cons;
            temp = [temp; con_i(:)']; %#ok<AGROW>
        end
        cons = temp;
        return;
    catch
    end
end

%% ========================================================================
%% 局部函数：提取第一非支配前沿
%% ========================================================================

function nd_idx = NDSortFirstFront(PopObj)

    N = size(PopObj, 1);
    dominated = false(N, 1);

    for i = 1:N
        for j = 1:N
            if i == j
                continue;
            end

            % 最小化问题：j dominates i
            if all(PopObj(j,:) <= PopObj(i,:)) && any(PopObj(j,:) < PopObj(i,:))
                dominated(i) = true;
                break;
            end
        end
    end

    nd_idx = ~dominated;
end

%% ========================================================================
%% 局部函数：格式化 Pareto Set 字符串
%% ========================================================================

function str = FormatParetoSet(objs, digits)

    if isempty(objs)
        str = '';
        return;
    end

    fmt = ['(%0.', num2str(digits), 'f,%0.', num2str(digits), 'f)'];

    parts = cell(size(objs,1), 1);

    for i = 1:size(objs,1)
        parts{i} = sprintf(fmt, objs(i,1), objs(i,2));
    end

    str = strjoin(parts, '; ');
end

%% ========================================================================
%% 局部函数：构造辅助原始输出表
%% ========================================================================

function out_cell = BuildRawOutputCell(data_mat, inst_labels, theta_vals, ratio_labels, value_name)

    num_inst = length(inst_labels);
    num_theta = length(theta_vals);
    num_ratio = length(ratio_labels);

    out_cell = cell(1 + num_inst*num_theta, 2 + num_ratio);

    out_cell{1,1} = 'Instance';
    out_cell{1,2} = '\theta';

    for rr = 1:num_ratio
        out_cell{1,2+rr} = [value_name, '_', ratio_labels{rr}];
    end

    row = 1;

    for ii = 1:num_inst
        for tt = 1:num_theta
            row = row + 1;

            if tt == 1
                out_cell{row,1} = inst_labels{ii};
            else
                out_cell{row,1} = '';
            end

            out_cell{row,2} = ['\theta=', num2str(theta_vals(tt))];

            for rr = 1:num_ratio
                out_cell{row,2+rr} = data_mat(ii,tt,rr);
            end
        end
    end
end