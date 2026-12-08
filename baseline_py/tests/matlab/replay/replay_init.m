function replay_init(u)
% Load a replay stream (vector of U(0,1) values) for the stand-ins in this folder.
global REPLAY
REPLAY.u = u(:)';
REPLAY.k = 0;
end
