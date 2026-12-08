function k = replay_used()
% Number of replay values consumed since replay_init.
global REPLAY
k = REPLAY.k;
end
