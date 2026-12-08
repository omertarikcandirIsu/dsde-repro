function p = randperm(n, k)
% Replay stand-in for randperm (test only): stable sort of n replay values.
[~, p] = sort(replay_take(n));
if nargin > 1, p = p(1:k); end
end
