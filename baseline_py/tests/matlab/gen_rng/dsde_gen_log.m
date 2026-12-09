function dsde_gen_log(stage, varargin)
% Append one record to the global GENLOG (generation-level RNG parity, test
% only). Called by the lines that gen_rng_parity.py inserts into a temporary
% copy of DSDE.m; it draws no random numbers and changes no variable.
global GENLOG
s = struct('stage', stage);
for i = 1:2:numel(varargin)
    s.(varargin{i}) = varargin{i+1};
end
if exist('replay_used', 'file') == 2
    s.used = replay_used();   % replay values consumed so far
else
    s.used = -1;              % built-in RNG (no replay)
end
GENLOG{end+1} = s;
end
