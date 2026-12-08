function d = replay_dims(args)
% Size arguments of rand/randi as MATLAB reads them: (), (n), (n,m,...), ([n m]).
if isempty(args)
    d = [1 1];
elseif numel(args) == 1
    a = args{1};
    if isscalar(a), d = [a a]; else, d = a(:)'; end
else
    d = cellfun(@(x) x, args);
end
end
