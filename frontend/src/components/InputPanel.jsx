import { useState, useRef, useEffect } from "react";

export default function InputPanel({ prompt, type, min, max, onSubmit }) {
    const [value, setValue] = useState("");
    const [error, setError] = useState("");
    const inputRef = useRef(null);

    useEffect(() => {
        // Focus input on mount
        if (inputRef.current) {
            inputRef.current.focus();
        }
    }, []);

    const handleSubmit = (e) => {
        e.preventDefault();

        if (!value.trim()) {
            setError("Please enter a value");
            return;
        }

        if (type === "number") {
            const num = parseInt(value, 10);
            if (isNaN(num)) {
                setError("Please enter a valid number");
                return;
            }
            if (min !== null && num < min) {
                setError(`Value must be at least ${min}`);
                return;
            }
            if (max !== null && num > max) {
                setError(`Value must be at most ${max}`);
                return;
            }
            onSubmit(num);
        } else {
            onSubmit(value.trim());
        }
    };

    const handleChange = (e) => {
        setValue(e.target.value);
        setError("");
    };

    return (
        <form onSubmit={handleSubmit} className="animate-fade-in w-full">
            <label className="block text-text text-base mb-3 font-medium">
                {prompt || "Enter your response:"}
            </label>

            <div className="flex gap-3 w-full">
                <input
                    ref={inputRef}
                    type={type === "number" ? "number" : "text"}
                    value={value}
                    onChange={handleChange}
                    min={min}
                    max={max}
                    className="flex-1 bg-surface0 text-text px-4 py-3 rounded-lg border border-surface1 focus:outline-none focus:border-blue focus:ring-1 focus:ring-blue placeholder:text-overlay0"
                    placeholder={
                        type === "number" ? "Enter a number..." : "Type here..."
                    }
                    autoFocus
                />
                <button type="submit" className="btn-primary whitespace-nowrap">
                    Submit
                </button>
            </div>

            {error && <p className="text-red text-sm mt-2">{error}</p>}

            {type === "number" && (min !== null || max !== null) && (
                <p className="text-overlay0 text-xs mt-2">
                    {min !== null && max !== null
                        ? `Enter a number between ${min} and ${max}`
                        : min !== null
                        ? `Minimum value: ${min}`
                        : `Maximum value: ${max}`}
                </p>
            )}
        </form>
    );
}
