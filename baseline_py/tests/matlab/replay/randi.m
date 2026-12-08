function r = randi(imax, varargin)
% Replay stand-in for randi(imax, dims...) (test only): floor(u*imax)+1.
d = replay_dims(varargin);
r = reshape(floor(replay_take(prod(d)) * imax) + 1, d);
end
