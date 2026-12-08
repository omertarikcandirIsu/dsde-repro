function r = rand(varargin)
% Replay stand-in for rand (test only): next prod(dims) values, column-major.
d = replay_dims(varargin);
r = reshape(replay_take(prod(d)), d);
end
