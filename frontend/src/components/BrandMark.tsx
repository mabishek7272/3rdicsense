import React from 'react';
import logo from '../assets/logo.png';

interface BrandMarkProps {
  className?: string;
}

export const BrandMark: React.FC<BrandMarkProps> = ({ className = '' }) => (
  <img
    src={logo}
    alt="C.S.E.N.S.E logo"
    className={`object-contain ${className}`}
    draggable={false}
  />
);
