%% Plot theta-ratio sensitivity results: dual-axis line + grouped bar
% Four figures are generated, one for each instance.
% Left axis : Obj1, shown by dashed lines and markers.
% Right axis: Obj2, shown by grouped bars.
% Missing / infeasible entries are marked by colored X and are not connected.

clc; clear; close all;

%% ========================= User settings =========================

excelPath = 'D:\OneDrive-CSU\OneDrive - csu.edu.cn\Experiment\2EVRPLDTW-LoadingQueue\Data_handle\Theta_Ratio_Sensitivity_Table.xlsx';

if ~isfile(excelPath)
    altPath = fullfile(pwd, 'Theta_Ratio_Sensitivity_Table.xlsx');
    if isfile(altPath)
        excelPath = altPath;
    else
        error('Excel file not found. Please check the path:\n%s', excelPath);
    end
end

outDir = fullfile(pwd, 'theta_ratio_dual_axis_figures');
if ~exist(outDir, 'dir')
    mkdir(outDir);
end

savePNG = true;
saveFIG = true;
pngDPI  = 600;

ratioLabels = {'3:7','4:6','5:5','6:4','7:3'};
thetaVals   = 0:5;

%% ========================= Style settings =========================

set(groot, 'defaultTextInterpreter', 'none');
set(groot, 'defaultLegendInterpreter', 'none');
set(groot, 'defaultAxesTickLabelInterpreter', 'none');

style.fontName   = pickEnglishFont();

style.colors = [ ...
    0.0000, 0.4470, 0.7410;   % theta=0
    0.8500, 0.3250, 0.0980;   % theta=1
    0.4660, 0.6740, 0.1880;   % theta=2
    0.4940, 0.1840, 0.5560;   % theta=3
    0.9290, 0.6940, 0.1250;   % theta=4
    0.3010, 0.7450, 0.9330];  % theta=5

style.markers    = {'o','s','d','^','v','p'};
style.lineWidth  = 2.0;
style.markerSize = 7.2;
style.barAlpha   = 0.32;
style.barWidth   = 0.11;
style.xMarkSize  = 65;

style.fontSizeAx = 11;
style.fontSizeLb = 13;
style.fontSizeLg = 10;
style.figPos     = [100, 100, 1180, 520];

%% ========================= Read Excel =========================

raw = readcell(excelPath, 'Sheet', 1);

% The first three rows are headers in your generated table
dataRows = raw(4:end, :);

% Remove fully empty rows
emptyRow = false(size(dataRows,1),1);
for i = 1:size(dataRows,1)
    emptyRow(i) = all(cellfun(@isCellEmpty, dataRows(i,:)));
end
dataRows = dataRows(~emptyRow, :);

%% ========================= Fill instance names =========================

instCol = dataRows(:,1);
currentInst = "";

for i = 1:size(dataRows,1)
    s = cellToStringSafe(instCol{i});

    if strlength(strtrim(s)) > 0
        currentInst = strtrim(s);
        instCol{i} = currentInst;
    else
        instCol{i} = currentInst;
    end
end

instStr = strings(size(instCol,1),1);
for i = 1:size(instCol,1)
    instStr(i) = cellToStringSafe(instCol{i});
end

% Remove rows that still have no valid instance name
validRows = strlength(strtrim(instStr)) > 0;
dataRows = dataRows(validRows,:);
instStr  = instStr(validRows);

instances = unique(instStr, 'stable');
instances = instances(strlength(strtrim(instances)) > 0);

numInst  = numel(instances);
numTheta = numel(thetaVals);
numRatio = numel(ratioLabels);

%% ========================= Parse Avg(Obj1,Obj2) =========================
% Table structure:
% col 1 = instance
% col 2 = theta
% ratio 3:7 -> Pareto Set col 3, Avg col 4
% ratio 4:6 -> Pareto Set col 5, Avg col 6
% ...
% ratio 7:3 -> Pareto Set col 11, Avg col 12

Obj1 = nan(numInst, numTheta, numRatio);
Obj2 = nan(numInst, numTheta, numRatio);

for r = 1:size(dataRows,1)

    instName = instStr(r);
    thetaStr = cellToStringSafe(dataRows{r,2});
    thetaVal = parseTheta(thetaStr);

    instIdx = find(instances == instName, 1);
    thetaIdx = find(thetaVals == thetaVal, 1);

    if isempty(instIdx) || isempty(thetaIdx)
        continue;
    end

    for rr = 1:numRatio
        avgCol = 4 + (rr-1)*2;
        if avgCol > size(dataRows,2)
            continue;
        end

        [a, b] = parseObjPair(dataRows{r, avgCol});
        Obj1(instIdx, thetaIdx, rr) = a;
        Obj2(instIdx, thetaIdx, rr) = b;
    end
end

%% ========================= Draw four figures =========================

for ii = 1:numInst

    instName = char(instances(ii));

    Y1 = squeeze(Obj1(ii,:,:));  % theta × ratio
    Y2 = squeeze(Obj2(ii,:,:));  % theta × ratio

    cfg.instName    = instName;
    cfg.ratioLabels = ratioLabels;
    cfg.thetaVals   = thetaVals;
    cfg.Y1          = Y1;
    cfg.Y2          = Y2;
    cfg.leftLabel   = 'Obj1: dispatch/activation cost';
    cfg.rightLabel  = 'Obj2: operational cost';
    cfg.xLabel      = 'Delivery:Pickup ratio';
    cfg.figName     = ['Theta_Ratio_', sanitizeFileName(instName)];

    fig = plotThetaRatioDualAxis(cfg, style);

    if savePNG
        exportgraphics(fig, fullfile(outDir, [cfg.figName, '.png']), 'Resolution', pngDPI);
    end

    if saveFIG
        savefig(fig, fullfile(outDir, [cfg.figName, '.fig']));
    end
end

disp('Plotting completed.');
disp(['Output folder: ', outDir]);

%% ========================================================================
%% Main plotting function
%% ========================================================================

function fig = plotThetaRatioDualAxis(cfg, style)

    ratioLabels = cfg.ratioLabels;
    thetaVals   = cfg.thetaVals;
    Y1 = cfg.Y1;  % theta × ratio
    Y2 = cfg.Y2;  % theta × ratio

    numTheta = numel(thetaVals);
    numRatio = numel(ratioLabels);

    x = 1:numRatio;
    offsets = linspace(-(numTheta-1)/2, (numTheta-1)/2, numTheta) * style.barWidth;
    lineOffsets = 0.65 * offsets;

    fig = figure('Color', 'w', 'Position', style.figPos);

    %% -------------------- Right axis: Obj2 grouped bars --------------------
    yyaxis right;
    hold on;

    hBar = gobjects(numTheta,1);

    for t = 1:numTheta
        xBar = x + offsets(t);
        yBar = Y2(t,:);

        % NaN will not be drawn as valid bars
        hBar(t) = bar(xBar, yBar, style.barWidth, ...
            'FaceColor', style.colors(t,:), ...
            'EdgeColor', style.colors(t,:), ...
            'LineWidth', 0.7);

        try
            hBar(t).FaceAlpha = style.barAlpha;
        catch
        end
    end

    rightLims = computeRightBarLims(Y2(:));
    ylim(rightLims);
    
    for t = 1:numTheta
        try
            hBar(t).BaseValue = rightLims(1);
        catch
        end
    end
    ylabel(cfg.rightLabel, 'FontName', style.fontName, ...
        'FontSize', style.fontSizeLb, 'Interpreter', 'none');

    % Mark missing bars on right axis
    yRightMark = rightLims(1) + 0.06 * (rightLims(2) - rightLims(1));
    for t = 1:numTheta
        missingIdx = isnan(Y2(t,:));
        if any(missingIdx)
            scatter(x(missingIdx) + offsets(t), ...
                yRightMark * ones(1, sum(missingIdx)), ...
                style.xMarkSize, ...
                'x', ...
                'MarkerEdgeColor', style.colors(t,:), ...
                'LineWidth', 1.5);
        end
    end

    %% -------------------- Left axis: Obj1 dashed lines --------------------
    yyaxis left;
    hold on;

    hLine = gobjects(numTheta,1);

    for t = 1:numTheta
        lineOffsets = 0.65 * offsets;
        xLine = x + lineOffsets(t);
        yLine = Y1(t,:);

        % NaN values naturally break the line segments
        hLine(t) = plot(xLine, yLine, ...
            'LineStyle', '--', ...
            'Color', style.colors(t,:), ...
            'Marker', style.markers{t}, ...
            'MarkerFaceColor', 'w', ...
            'MarkerEdgeColor', style.colors(t,:), ...
            'LineWidth', style.lineWidth, ...
            'MarkerSize', style.markerSize);
    end

    leftLims = computeLeftLineLims(Y1(:));
    ylim(leftLims);
    ylabel(cfg.leftLabel, 'FontName', style.fontName, ...
        'FontSize', style.fontSizeLb, 'Interpreter', 'none');

    % Mark missing line points on left axis
    yLeftMark = leftLims(1) + 0.06 * (leftLims(2) - leftLims(1));
    for t = 1:numTheta
        missingIdx = isnan(Y1(t,:));
        if any(missingIdx)
            scatter(x(missingIdx) + lineOffsets(t) + offsets(t), ...
                yLeftMark * ones(1, sum(missingIdx)), ...
                style.xMarkSize, ...
                'x', ...
                'MarkerEdgeColor', style.colors(t,:), ...
                'LineWidth', 1.5);
        end
    end

    %% -------------------- Axes setting --------------------
    xlim([0.45, numRatio + 0.55]);
    xticks(x);
    xticklabels(ratioLabels);

    xlabel(cfg.xLabel, 'FontName', style.fontName, ...
        'FontSize', style.fontSizeLb, 'Interpreter', 'none');

    ax = gca;
    ax.FontName = style.fontName;
    ax.FontSize = style.fontSizeAx;
    ax.LineWidth = 1.0;
    ax.Box = 'on';
    ax.XGrid = 'on';
    ax.YGrid = 'on';
    ax.GridAlpha = 0.12;
    ax.Layer = 'top';

    % title(cfg.instName, 'FontName', style.fontName, ...
    %     'FontSize', 14, 'FontWeight', 'bold', 'Interpreter', 'none');

    %% -------------------- Legend --------------------
    % The same color is used for Obj1 line and Obj2 bar under each theta.
    thetaLabels = arrayfun(@(z) sprintf('\\theta=%d line(Obj1)/bar(Obj2)', z), ...
        thetaVals, 'UniformOutput', false);
    
    lgd = legend(hLine, thetaLabels, ...
        'Location', 'northoutside', ...
        'NumColumns', 3, ...
        'FontName', style.fontName, ...
        'FontSize', style.fontSizeLg, ...
        'Box', 'off');
    
    try
        lgd.Interpreter = 'tex';
    catch
    end

 

    %% -------------------- Annotation --------------------
    yyaxis left;
    



    hold off;
end

%% ========================================================================
%% Helper: left-axis limits for Obj1 line
%% ========================================================================

function lims = computeLeftLineLims(y)

    y = y(~isnan(y) & ~isinf(y));

    if isempty(y)
        lims = [0, 1];
        return;
    end

    ymin = min(y);
    ymax = max(y);

    if abs(ymax - ymin) < 1e-10
        pad = max(1, 0.08 * max(abs(ymax), 1));
        lims = [ymin - pad, ymax + pad];
        return;
    end

    span = ymax - ymin;
    pad = 0.16 * span;

    lims = [ymin - pad, ymax + pad];

    % Objective values are non-negative
    lims(1) = max(0, lims(1));
end

%% ========================================================================
%% Helper: right-axis limits for Obj2 bars
%% ========================================================================

function lims = computeRightBarLims(y)

    y = y(~isnan(y) & ~isinf(y));

    if isempty(y)
        lims = [0, 1];
        return;
    end

    ymin = min(y);
    ymax = max(y);

    if abs(ymax - ymin) < 1e-10
        pad = max(0.15 * abs(ymax), 0.5);
        lims = [max(0, ymin - pad), ymax + pad];
        return;
    end

    span = ymax - ymin;

    % 局部放大右轴：上下各留 18% 空间
    lower = ymin - 0.18 * span;
    upper = ymax + 0.22 * span;

    % 不让下界低于 0，但也不强制从 0 开始
    lower = max(0, lower);

    % 如果 lower 太接近 0，说明数值本身跨度较大，可以保留 0 基线
    if lower < 0.15 * ymax
        lower = 0;
    end

    lims = [lower, upper];
end

%% ========================================================================
%% Helper: parse theta
%% ========================================================================

function thetaVal = parseTheta(thetaStr)

    thetaStr = char(string(thetaStr));
    token = regexp(thetaStr, '(\d+)', 'tokens', 'once');

    if isempty(token)
        thetaVal = NaN;
    else
        thetaVal = str2double(token{1});
    end
end

%% ========================================================================
%% Helper: parse "(Obj1, Obj2)"
%% ========================================================================

function [obj1, obj2] = parseObjPair(x)

    obj1 = NaN;
    obj2 = NaN;

    if isCellEmpty(x)
        return;
    end

    s = cellToStringSafe(x);
    s = strtrim(s);

    if strlength(s) == 0
        return;
    end

    token = regexp(char(s), '\(?\s*([-+]?\d*\.?\d+)\s*,\s*([-+]?\d*\.?\d+)\s*\)?', ...
        'tokens', 'once');

    if isempty(token)
        return;
    end

    obj1 = str2double(token{1});
    obj2 = str2double(token{2});
end

%% ========================================================================
%% Helper: empty cell judgment
%% ========================================================================

function tf = isCellEmpty(x)

    tf = false;

    if isempty(x)
        tf = true;
        return;
    end

    if ismissingValue(x)
        tf = true;
        return;
    end

    if ischar(x)
        tf = isempty(strtrim(x));
        return;
    end

    if isstring(x)
        tf = all(ismissing(x)) || all(strlength(strtrim(x)) == 0);
        return;
    end

    if isnumeric(x)
        tf = isempty(x) || all(isnan(x));
        return;
    end
end

%% ========================================================================
%% Helper: robust missing-value judgment
%% ========================================================================

function tf = ismissingValue(x)

    tf = false;

    try
        tf = ismissing(x);
        if numel(tf) > 1
            tf = all(tf);
        end
        return;
    catch
    end

    try
        sx = string(x);
        tf = ismissing(sx) || strlength(strtrim(sx)) == 0;
    catch
        tf = false;
    end
end

%% ========================================================================
%% Helper: safe cell/string conversion
%% ========================================================================

function s = cellToStringSafe(x)

    if isempty(x)
        s = "";
        return;
    end

    if ismissingValue(x)
        s = "";
        return;
    end

    try
        if isnumeric(x)
            if isempty(x) || all(isnan(x))
                s = "";
            else
                s = string(x);
            end
        elseif ischar(x)
            s = string(x);
        elseif isstring(x)
            if all(ismissing(x))
                s = "";
            else
                s = string(x);
            end
        else
            s = string(x);
            if ismissing(s)
                s = "";
            end
        end
    catch
        s = "";
    end
end

%% ========================================================================
%% Helper: font
%% ========================================================================

function fontName = pickEnglishFont()

    fontName = 'Times New Roman';

    try
        f = listfonts;
        if any(strcmpi(f, 'Times New Roman'))
            fontName = 'Times New Roman';
        elseif any(strcmpi(f, 'Arial'))
            fontName = 'Arial';
        elseif any(strcmpi(f, 'Helvetica'))
            fontName = 'Helvetica';
        else
            fontName = 'Times';
        end
    catch
    end
end

%% ========================================================================
%% Helper: sanitize file name
%% ========================================================================

function s = sanitizeFileName(s)

    s = regexprep(s, '[\\/:*?"<>|,]', '_');
    s = regexprep(s, '\s+', '_');
end










