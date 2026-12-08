function r = unifrnd(a, b)
% Stand-in for the Statistics Toolbox unifrnd (same-size a, b).
r = a + (b - a) .* rand(size(a));
end
