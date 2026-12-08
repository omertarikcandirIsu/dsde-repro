function v = replay_take(n)
% Next n values of the replay stream (row vector).
global REPLAY
if isempty(REPLAY) || ~isfield(REPLAY, 'u')
    error('replay:empty', 'replay stream not initialised');
end
if REPLAY.k + n > numel(REPLAY.u)
    error('replay:exhausted', 'replay stream exhausted (%d+%d > %d)', REPLAY.k, n, numel(REPLAY.u));
end
v = REPLAY.u(REPLAY.k+1 : REPLAY.k+n);
REPLAY.k = REPLAY.k + n;
end
